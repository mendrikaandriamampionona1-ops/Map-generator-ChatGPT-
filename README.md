# PBS2 Map Generator — prototype 0.3 (ultra-realistic pipeline)

This project is an Android Java prototype that retrieves a real driving route and elevation samples. It is **not yet a finished APK** and does not claim a tested in-game PBS2 export.

## What's added in this package

- Companion OBJ builder: `tools_json_to_obj.py` converts the app's route JSON into a 3D OBJ scene and MTL material file.
- Terrain strip is 100 m wide (50 m on each side of the route).
- Road ribbon, varied low-poly tree silhouettes (four types), and five house variations are generated as OBJ geometry.
- Material slots point to separate PNG texture names so the user's own textures can replace them without rebuilding the geometry.
- A report records whether terrain cross-section elevations were supplied.

## Important terrain accuracy note

The current Android app collects elevation samples along the road centerline only. The OBJ builder can consume `terrain_cross_sections` in the route JSON for true lateral terrain elevations, but the current app does not yet fetch those cross-sections. Without them, the 50 m side terrain inherits centerline heights and is only a broad preliminary terrain strip, not a true 50 m-wide DEM reconstruction. A later version must query a DEM/elevation grid across the full corridor and triangulate it.

## Two-hour route requirement

A 2-hour journey is a target, not something that can be guaranteed by a short origin-destination pair. Choose real endpoints whose road journey is about 120 minutes. The generator should display the actual provider duration and warn when it is shorter than the requested target; it must not invent road segments to pad time.

## Generate OBJ from an app export

1. Export route JSON from the Android app.
2. On a PC with Python 3, run:

   `python tools_json_to_obj.py PBS2_terrain_export.json --out MyMap --trees 180 --houses 35`

3. Open `MyMap/route_scenery.obj` in Blender. Its material library is `pbs2_materials.mtl`.
4. Replace the listed PNG files in `MyMap/textures/` with the user's own textures. Texture files were not included in the conversation, so no personal texture is embedded in this prototype.
5. Inspect scale, normals, collisions, UVs, and material settings in Blender before any game conversion.

## Data sources and compatibility

- Routes/elevation retrieval in the Android prototype uses Google Routes API and Google Elevation API. Configure API access and billing/quota in Google Cloud, and follow Google's current terms for storing, exporting, and using the returned data.
- OpenStreetMap can be used as a separate road/building/POI source with attribution and ODbL obligations. Do not treat Google Maps content as freely exportable to arbitrary game assets.
- Proton Bus map documentation describes map folder structure and supported 3D formats. The current official documentation should be checked against the exact target game version. OBJ is an interchange format for Blender; it is not by itself proof that PBS2 directly loads OBJ.

## Next technical milestones

1. Ask the user for a sample working map package and exact game/version screen.
2. Implement corridor DEM sampling across the full 100 m terrain width.
3. Add proper UV mapping, normal maps, PBR materials, collision meshes, LODs, and optimized instancing.
4. Implement and test the correct PBS2-specific conversion/export structure for the user's exact game version.
5. Build/sign the Android APK after testing on-device.

## Version 0.4: limite 600 km et édition de scène

- La génération de route est plafonnée à **600 km réels** : l'application refuse un itinéraire plus long après réception de la distance Google Routes. Le générateur OBJ applique aussi ce contrôle.
- Une bibliothèque de **9 modèles OBJ réutilisables** est fournie : maison rurale, étal de marché, abribus, poteau électrique, panneau routier, clôture, palmier, buse de drainage et barrière béton.
- `tools/scene_editor.py` permet de préparer les placements et modifications dans `scene_edits.json` :

```bash
python tools/scene_editor.py scene_edits.json add abribus01 bus_stop_shelter --x 12 --y 40 --z 0
python tools/scene_editor.py scene_edits.json move abribus01 --x 15 --y 42
python tools/scene_editor.py scene_edits.json rotate abribus01 --z 90
python tools/scene_editor.py scene_edits.json scale abribus01 1.2
python tools/scene_editor.py scene_edits.json texture abribus01 roof textures/toit_perso.png
python tools/scene_editor.py scene_edits.json delete abribus01
```

- Appliquer les placements à une scène OBJ déjà générée :

```bash
python tools/apply_scene_edits.py scene_edits.json --base PBS2_OBJ_Export/route_scenery.obj --out PBS2_OBJ_Export/route_scenery_edited.obj
```

Les commandes d'édition déplacent, tournent, redimensionnent, suppriment les instances et associent des textures par matériau. Les textures doivent être copiées dans le dossier `textures/` et rester accessibles à côté du MTL.

**Limite honnête de cette version :** l'éditeur de scène livré ici est un outil compagnon Python basé sur un manifeste, pas encore une interface 3D tactile intégrée à l'APK. L'application Android actuelle récupère la route et exporte le JSON ; elle ne permet pas encore de saisir les objets à l'écran. Les modèles sont des bases procédurales OBJ, pas des scans photogrammétriques. Il faut encore ajouter un viewport 3D Android, le glisser-déposer tactile, le sélecteur de texture et valider l'import/conversion PBS2 sur une map de test réelle.
