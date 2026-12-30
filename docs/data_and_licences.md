# Data, models and licences

| Item | Used for | Licence and access |
|---|---|---|
| [datameet/railways](https://github.com/datameet/railways) | Pattern of evening train times | CC0. A 13-row extract is in `data/`. |
| [DM-Count](https://github.com/cvlab-stonybrook/DM-Count) weights via [lwcc_weights](https://github.com/tersekmatija/lwcc_weights) | Vision test | MIT repositories. Weights download on first use and are not in this repository. |
| [ShanghaiTech crowd dataset](https://github.com/desenzhou/ShanghaiTechDataset) (Zhang et al. 2016) | Vision test images with head counts | Repository under BSD 2-Clause. Photos are not redistributed here; download them yourself. |
| [JuPedSim](https://www.jupedsim.org) | Detailed FOB model | LGPL-3.0, installed from PyPI |
| PyTorch, LightGBM, Stable-Baselines3, Gymnasium, FastAPI, Numba, scikit-learn | Models and server | Permissive licences (BSD, MIT, Apache 2.0) |

Not used: `data.gov.in` publishes an Indian Railways timetable, but its catalogue page listed no files when checked on 31 December 2026.
No real passenger data of any kind is used. The vision test reports counts only: no faces, identities or tracking.

To repeat the vision test, unpack ShanghaiTech so that `part_A/test_data/images` exists, then run
`pip install -e ".[vision]"` and `python -m stationtwin.vision.evaluate --data path/to/ShanghaiTech`.
