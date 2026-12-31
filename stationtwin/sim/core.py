"""Mesoscopic crowd simulator.

Every passenger is one record, so conservation can be checked exactly, but nobody has x/y coordinates: a
passenger walks through a cell at the speed given by that cell's density, then queues at a portal whose flow
is limited by width, stair/level capacity, counterflow and crowding downstream. That keeps a 4 hour evening
to a fraction of a second.
"""

import numpy as np
from numba import njit

# passenger status
NOT_YET, INSIDE, BOARDED, EXITED = range(4)
# outcome of departing passengers
OUT_NONE, OUT_MISSED, OUT_NO_SPACE = range(3)
# passenger kind
RESERVED, WAITLISTED, ARRIVING, ARRIVING_REAR = range(4)

RHO_JAM = 5.4
# Weidmann (1993) speed-density curves: free speed, shape
LEVEL = (1.34, 1.913)
STAIR_UP = (0.610, 3.722)
STAIR_DOWN = (0.694, 3.802)
RHO_HARD = 6.5  # nobody can enter a cell above this (assumed)
SUPPLY_FLOOR = 0.2  # flow through a packed crowd never drops to zero: people still filter past (assumed)
# Measured: real two-way streams at 4.0 to 4.6 people/m2 still moved 0.63 people per metre and second, half of the
# model's peak flow (data/real/pedestrian_speed_density.json).
SUPPLY_SWAP = 0.5
LANE_SHARE = 0.35  # (assumed)
SUPPLY_JOIN = 0.05  # few people choose to join a packed crowd (assumed)


@njit(cache=True)
def walk_speed(rho, v0, gamma, floor):
    if rho < 0.05:
        return v0
    if rho >= RHO_JAM:
        return floor
    return max(floor, v0 * (1 - np.exp(-gamma * (1 / rho - 1 / RHO_JAM))))


def _peak(v0, g):
    r = np.linspace(0.1, 5.3, 2000)
    f = r * v0 * (1 - np.exp(-g * (1 / r - 1 / RHO_JAM)))
    return float(f.max()), float(r[f.argmax()])


J_LEVEL, RC_LEVEL = _peak(*LEVEL)
J_UP, RC_UP = _peak(*STAIR_UP)
J_DOWN, RC_DOWN = _peak(*STAIR_DOWN)


@njit(cache=True)
def _supply(rho, v0, g, jmax, rc, floor):
    """Share of peak flow that a cell can still accept at density rho."""
    if rho <= rc:
        return 1.0
    return rho * walk_speed(rho, v0, g, floor) / jmax if rho < RHO_JAM else 0.0


@njit(cache=True)
def advance(
    nsteps,
    dt,
    tstep,
    ptr,
    # station
    kind,
    area,
    length,
    fob,
    pa,
    pb,
    pw,
    pid,
    nxt,
    nxt_free,
    fore,
    gate,
    hold,
    conc,
    rent,
    # passengers
    pcell,
    pdist,
    pwait,
    pstat,
    pout,
    pkind,
    ptrain,
    phalf,
    pvar,
    pcomp,
    pu,
    preact,
    pspawn,
    pspeed,
    pexp,
    ptq,
    pth,
    pknown,
    ptend,
    # trains
    tplat,
    tplat_new,
    tchange,
    tann,
    tarr,
    tdep,
    tspare,
    tstag,
    tstag_ann,
    tboard_l,
    tboard_r,
    plat_cell,
    # state and accounting
    N,
    credit,
    flow,
    share,
    pm_d,
    pm_w,
    peak,
    # controls and behaviour
    entry,
    hold_on,
    reroute,
    staff_fob,
    comply,
    react_scale,
    counter_loss,
    floor,
    staff_gain,
    stair_cap,
    stagger_comply,
    rho_danger,
    rho_warn,
    hold_limit,
    stagger_s,
):
    nc = kind.shape[0]
    npor = pa.shape[0]
    ntr = tarr.shape[0]
    npax = pcell.shape[0]
    req = np.zeros((npor, 2))
    nx = np.zeros(npax, np.int64)
    rho = np.zeros(nc)
    vlev = np.zeros(nc)
    vup = np.zeros(nc)
    vdn = np.zeros(nc)
    sup = np.zeros(nc)
    allow = np.zeros((npor, 2))
    swap = np.zeros((npor, 2))
    bcred = np.zeros((ntr, 2))
    for _s in range(nsteps):
        t = tstep * dt
        # spawning, in time order
        while ptr < npax and pspawn[ptr] <= t:
            p = ptr
            c = fore
            if pkind[p] >= ARRIVING:
                c = plat_cell[tplat[ptrain[p]], phalf[p]]
            elif pvar[p] >= 2:  # rear entrance user
                c = rent
            if pvar[p] >= 2:
                pvar[p] -= 2
            pcell[p] = c
            pdist[p] = length[c] * (0.3 + 0.7 * pu[p])
            pwait[p] = 0
            pstat[p] = INSIDE
            N[c] += 1
            ptr += 1
        for c in range(nc):
            r = N[c] / area[c]
            rho[c] = r
            if kind[c] == 2:
                vup[c] = walk_speed(r, 0.610, 3.722, floor)
                vdn[c] = walk_speed(r, 0.694, 3.802, floor)
                sup[c] = _supply(r, 0.610, 3.722, J_UP, RC_UP, floor)
            else:
                vlev[c] = walk_speed(r, 1.34, 1.913, floor)
                sup[c] = _supply(r, 1.34, 1.913, J_LEVEL, RC_LEVEL, floor)
            if kind[c] != 0:
                if r > peak[c]:
                    peak[c] = r
                if r >= rho_danger:
                    pm_d[c] += N[c] * dt / 60
                if r >= rho_warn:
                    pm_w[c] += N[c] * dt / 60
        req[:] = 0
        # decisions and walking
        for p in range(ptr):
            if pstat[p] != INSIDE:
                continue
            c = pcell[p]
            k = ptrain[p]
            g = 0
            if rho[c] >= rho_danger:
                pexp[p] = 1
            if pwait[p] == 1 and tstep % 3 != 0:  # people standing still look up every 15 s, not every 5 s
                if c == hold:
                    pth[p] += dt
                continue
            if pkind[p] == ARRIVING:
                g = 0
            elif pkind[p] == ARRIVING_REAR:
                g = 1
            elif pout[p] != OUT_NONE:
                g = 0
            elif t >= tdep[k]:
                pout[p] = OUT_MISSED if (pkind[p] == RESERVED or tspare[k] > 0) else OUT_NO_SPACE
                g = 0
            else:
                # what platform does this passenger believe in?
                if pknown[p] < 0:
                    if (
                        t
                        >= tann[k]
                        + preact[p] * react_scale
                        + (tstag_ann[k] if pcomp[p] < stagger_comply else 0.0) * pu[p] * stagger_s
                    ):
                        pknown[p] = tplat[k]
                    # people arriving after an announced change already hear the new platform
                elif pknown[p] != tplat[k] and t >= tchange[k]:
                    if (
                        t
                        >= tchange[k]
                        + preact[p] * react_scale
                        + (tstag[k] if pcomp[p] < stagger_comply else 0.0) * pu[p] * stagger_s
                    ):
                        pknown[p] = tplat[k]
                if pknown[p] >= 0:
                    g = plat_cell[pknown[p], phalf[p]]
                else:
                    g = conc
                    if c == rent:
                        g = rent
                if hold_on and (c == fore or c == hold) and tdep[k] - t > 35 * 60 and pcomp[p] < 0.9:
                    g = hold if (c == hold or rho[hold] < hold_limit) else fore
            if c == hold:
                pth[p] += dt
            if c == g:
                if c == 0 or c == 1:
                    continue
                pwait[p] = 1
                pdist[p] = 0
                nx[p] = -1
                continue
            if pwait[p] == 1:  # was standing still, now has to cross part of the zone
                pwait[p] = 0
                pdist[p] = 0.5 * length[c] * (0.4 + 1.2 * pu[p])
            v = pvar[p]
            if reroute > 0 and fob[c] == 0 and pcomp[p] < comply:
                v = reroute - 1
                pvar[p] = v
            n = nxt[v, g, c]
            if n < 0:
                n = nxt_free[v, g, c]
            nx[p] = n
            if kind[c] == 2:
                sp = vup[c] if kind[n] == 3 else vdn[c]
            else:
                sp = vlev[c]
            q = pid[c, n]
            if (fob[c] > 0 or c == gate) and rho[c] > 1.0:
                # A queue moves up as fast as its front is served. Without this, a full landing in front of free stairs
                # would discharge more slowly the fuller it gets, which measured queues do not do.
                j = J_UP * stair_cap if (kind[c] == 2 or kind[n] == 2) else J_LEVEL
                mine = share[q, 0 if pa[q] == c else 1]
                low = SUPPLY_SWAP if (mine < 1 and fob[n] > 0) else SUPPLY_JOIN
                front = pw[q] * j * max(sup[n], low) * mine
                sp = max(sp, min(0.6, front * length[c] / (rho[c] * area[c])))
            if pdist[p] > 0:
                pdist[p] -= sp * pspeed[p] * dt
            if pdist[p] <= 0:
                req[q, 0 if pa[q] == c else 1] += 1
        # portal capacity this step
        for q in range(npor):
            r0 = req[q, 0]
            r1 = req[q, 1]
            if r0 + r1 == 0:
                credit[q, 0] = 0
                credit[q, 1] = 0
                share[q, 0] = 1
                share[q, 1] = 1
                continue
            a = pa[q]
            b = pb[q]
            st_ = kind[a] == 2 or kind[b] == 2
            j = J_LEVEL
            if st_:
                j = J_UP * stair_cap
            f0 = r0 / (r0 + r1)
            if r0 > 0 and r1 > 0:
                # Streams form lanes: the weaker one keeps up to a third of the width if it has the people to fill it.
                full = pw[q] * j * dt
                f0 = max(f0, min(LANE_SHARE, r0 / full))
                f0 = min(f0, 1 - min(LANE_SHARE, r1 / full))
            share[q, 0] = f0
            share[q, 1] = 1 - f0
            eff = 1.0
            if fob[a] > 0 or fob[b] > 0:
                loss = counter_loss
                if staff_fob > 0 and (fob[a] == staff_fob or fob[b] == staff_fob):
                    loss *= 0.4
                    eff += staff_gain
                # counterflow anywhere on the shared stair or deck costs capacity
                eff *= 1 - loss * 4 * f0 * (1 - f0)
            cap = pw[q] * j * dt * eff
            if (a == fore or a == hold) and b == gate:
                c0 = cap * f0 * entry
                c1 = cap * (1 - f0)
            elif a == rent:  # the rear entrance follows the same entry order
                c0 = cap * f0 * entry
                c1 = cap * (1 - f0)
            else:
                c0 = cap * f0
                c1 = cap * (1 - f0)
            # People already on stairs or a deck are pushed through; people outside mostly stop joining. When two
            # streams meet head-on in a packed crowd they still swap places, as real two-way corridors show.
            low0 = SUPPLY_FLOOR if kind[a] == 2 or kind[a] == 3 else SUPPLY_JOIN
            low1 = SUPPLY_FLOOR if kind[b] == 2 or kind[b] == 3 else SUPPLY_JOIN
            if r0 > 0 and r1 > 0 and fob[a] > 0 and fob[b] > 0:
                low0 = low1 = SUPPLY_SWAP
            c0 *= max(sup[b], low0)
            c1 *= max(sup[a], low1)
            allow[q, 0] = min(credit[q, 0] + c0, c0 + 1)
            allow[q, 1] = min(credit[q, 1] + c1, c1 + 1)
        # In a packed two-way stream, as many people as can pass in both directions simply trade places.
        for q in range(npor):
            k2 = 0.0
            if req[q, 0] > 0 and req[q, 1] > 0 and fob[pa[q]] > 0 and fob[pb[q]] > 0:
                k2 = np.floor(min(allow[q, 0], allow[q, 1], req[q, 0], req[q, 1]))
            swap[q, 0] = k2
            swap[q, 1] = k2
        # moves
        for p in range(ptr):
            if pdist[p] > 0 or pwait[p] == 1 or pstat[p] != INSIDE:
                continue
            c = pcell[p]
            n = nx[p]
            if n < 0:
                continue
            q = pid[c, n]
            d = 0 if pa[q] == c else 1
            fits = N[n] < RHO_HARD * area[n]
            if allow[q, d] >= 1 and (fits or swap[q, d] >= 1):
                if not fits:
                    swap[q, d] -= 1
                allow[q, d] -= 1
                flow[q, d] += 1
                N[c] -= 1
                N[n] += 1
                pcell[p] = n
                pdist[p] = length[n] + max(pdist[p], -2.0)
                if kind[n] == 0:
                    pstat[p] = EXITED
                    ptend[p] = t
            else:
                ptq[p] += dt
        for q in range(npor):
            if req[q, 0] + req[q, 1] > 0:
                credit[q, 0] = allow[q, 0]
                credit[q, 1] = allow[q, 1]
        # boarding: alighting passengers come first, reserved passengers always have a place
        for k in range(ntr):
            if t >= tarr[k] + 60 and t < tdep[k]:
                bcred[k, 0] = min(bcred[k, 0] + tboard_r[k] * dt / 2, tboard_r[k] * dt)
                bcred[k, 1] = min(bcred[k, 1] + tboard_r[k] * dt / 2, tboard_r[k] * dt)
        boarding = False
        for k in range(ntr):
            boarding = boarding or (t >= tarr[k] + 60 and t < tdep[k])
        for p in range(ptr if boarding else 0):
            if pwait[p] == 0 or pknown[p] < 0 or pstat[p] != INSIDE or pkind[p] >= ARRIVING:
                continue
            k = ptrain[p]
            if t < tarr[k] + 60 or t >= tdep[k] or pknown[p] != tplat[k]:
                continue
            if pcell[p] != plat_cell[tplat[k], phalf[p]]:
                continue
            if pkind[p] == WAITLISTED and tspare[k] <= 0:
                pout[p] = OUT_NO_SPACE
                continue
            if bcred[k, phalf[p]] >= 1:
                bcred[k, phalf[p]] -= 1
                if pkind[p] == WAITLISTED:
                    tspare[k] -= 1
                pstat[p] = BOARDED
                ptend[p] = t
                N[pcell[p]] -= 1
                tboard_l[k] += 1
        # platform changes take effect for the public at tchange
        for k in range(ntr):
            if tplat_new[k] >= 0 and t >= tchange[k]:
                tplat[k] = tplat_new[k]
                tplat_new[k] = -1
        tstep += 1
    return tstep, ptr


@njit(cache=True)
def rollout(
    minutes,
    steps,
    end_step,
    staff_fob,
    staff_from,
    peaks,
    dt,
    tstep,
    ptr,
    kind,
    area,
    length,
    fob,
    pa,
    pb,
    pw,
    pid,
    nxt,
    nxt_free,
    fore,
    gate,
    hold,
    conc,
    rent,
    pcell,
    pdist,
    pwait,
    pstat,
    pout,
    pkind,
    ptrain,
    phalf,
    pvar,
    pcomp,
    pu,
    preact,
    pspawn,
    pspeed,
    pexp,
    ptq,
    pth,
    pknown,
    ptend,
    tplat,
    tplat_new,
    tchange,
    tann,
    tarr,
    tdep,
    tspare,
    tstag,
    tstag_ann,
    tboard_l,
    tboard_r,
    plat_cell,
    N,
    credit,
    flow,
    share,
    pm_d,
    pm_w,
    peak,
    entry,
    hold_on,
    reroute,
    comply,
    react_scale,
    counter_loss,
    floor,
    staff_gain,
    stair_cap,
    stagger_comply,
    rho_danger,
    rho_warn,
    hold_limit,
    stagger_s,
):
    """Run whole minutes in one compiled call and record the highest density in each five-minute window.
    Same dynamics as calling `advance` minute by minute; used for forecasting and search."""
    for m in range(minutes):
        if tstep >= end_step:
            break
        staff = staff_fob if tstep >= staff_from else 0
        tstep, ptr = advance(
            steps,
            dt,
            tstep,
            ptr,
            kind,
            area,
            length,
            fob,
            pa,
            pb,
            pw,
            pid,
            nxt,
            nxt_free,
            fore,
            gate,
            hold,
            conc,
            rent,
            pcell,
            pdist,
            pwait,
            pstat,
            pout,
            pkind,
            ptrain,
            phalf,
            pvar,
            pcomp,
            pu,
            preact,
            pspawn,
            pspeed,
            pexp,
            ptq,
            pth,
            pknown,
            ptend,
            tplat,
            tplat_new,
            tchange,
            tann,
            tarr,
            tdep,
            tspare,
            tstag,
            tstag_ann,
            tboard_l,
            tboard_r,
            plat_cell,
            N,
            credit,
            flow,
            share,
            pm_d,
            pm_w,
            peak,
            entry,
            hold_on,
            reroute,
            staff,
            comply,
            react_scale,
            counter_loss,
            floor,
            staff_gain,
            stair_cap,
            stagger_comply,
            rho_danger,
            rho_warn,
            hold_limit,
            stagger_s,
        )
        w = min(m // 5, peaks.shape[0] - 1)
        for c in range(kind.shape[0]):
            if kind[c] != 0:
                peaks[w, c] = max(peaks[w, c], N[c] / area[c])
    return tstep, ptr
