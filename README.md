# Robo Soccer bot

Chassis for four OG555 12 V 500 RPM geared motors. Open `docs/index.html` in a browser.

| Page | What is there |
|---|---|
| `index.html` | Overview |
| `viewer.html` | Full-screen 3D model, all three versions |
| `layout.html` | Top view and front hook space |
| `files.html` | STEP, STL and DXF for version 3 |
| `plan.html` | Open questions, build order, mechanical and electrical rules |
| `history.html` | Versions 1 to 3 |
| `sources.html` | Outside CAD and references |

| Folder | Contents |
|---|---|
| `cad/v3.py` | Version 3 GI body on the version 2 chassis. |
| `cad/generate.py` | Version 2 model. It reuses the motor mounts from `cad/v1.py`. |
| `docs/v1`, `docs/v2`, `docs/v3` | CAD files and viewer meshes for each version. |
| `firmware/` | `v1_reference.ino`, the previous competition sketch, unchanged. |
| `reference/` | Vendor CAD downloaded for study. Not committed, because no licence is stated. |

The earlier robot (BTS7960, 300 RPM motors) is on `main` and at the tag `v1-bts7960-archive`.

## Rebuild the CAD

```
uv venv -p 3.12 .venv
uv pip install -p .venv build123d
.venv\Scripts\python cad\v3.py
```

## Status

Parts are checked against each other for overlap. Nothing has been printed, machined, bent or
fitted to a real motor, and no strength or impact analysis has been run.

## Open questions

1. The old rule summary caps motors at 300 RPM. These are 500 RPM.
2. Version 2 is estimated at about 4.5 kg. The old limit was 4 kg.
3. No datasheet was found for "BTS6050". Confirm the driver chip.
