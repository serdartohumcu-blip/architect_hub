# Studio Tobaz — architect hub

Project hub for Studio Tobaz (TOBΛZ · "Spaces, realized."). It's a single-page app in `index.html` that runs as a Claude artifact.

- Projects with photos, budget, expenses, planning and to-dos
- Design workspace: upload a LiDAR scan (Lagarsoft / Apple RoomPlan `scan.json` or DXF) and photos, and it generates the 2D plan
- Interior design in 3D, real products with prices, and technical plans for power, water and heating
- Client booklet and quote, both as PDF
- Drawing sheets:
  - **T-01 technical**: 3D cut-away views, exterior, a 1:50 plan, specification and title block
  - **A-01 presentation**

## Open it with the current projects

You need Python 3 and an internet connection (the 3D part loads from a CDN).

```bash
python3 start.py
```

Then open http://localhost:8800. What you change there is saved in `data/`; commit that folder to share it.

## Files

- `index.html`: the app
- `interior3d.js`: the 3D interiors
- `data/projects/`: one file per project, with its scan, plans, design, products and quote
- `start.py`: runs the hub on your own computer

The projects here are a copy. The hub on claude.ai keeps its own database, and the two do not update each other. Asking Claude for new plans works only on claude.ai.
