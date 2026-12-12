from pathlib import Path

shots = [
    ('Golden Gate', (-3174,4470,158), (-3090,4930,135), (16,79,12), 31),
    ('Presidio', (-4810,3180,510), (-1800,2200,45), (400,-95,-65), 36),
    ('Golden Gate Park', (-6840,-600,900), (-2480,-160,0), (625,80,-70), 35),
    ('Sunset', (-5340,-4590,930), (-3410,-1360,55), (330,365,35), 39),
    ('Twin Peaks', (-1780,-2360,494), (1340,210,130), (135,130,40), 41),
    ('Southern districts', (1220,-7400,1450), (2140,-2410,0), (240,680,-90), 32),
    ('Bay Bridge', (5960,2230,264), (4750,2370,94), (-130,125,40), 34),
    ('Embarcadero', (4850,3030,130), (4020,2550,85), (-50,98,30), 32),
    ('North Beach', (2680,3780,435), (3730,2520,132), (195,-129,-50), 42),
    ('Pacific skyline', (5390,1030,483), (3570,2450,133), (180,260,30), 44),
]
steps = 6
frames = 120

if __name__ == '__main__':
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(Path('San Francisco - Pacific.blend').resolve()))
    scene = bpy.context.scene
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 3
    scene.cycles.max_bounces = 2
    scene.render.fps = 24
    scene.frame_end = frames * len(shots)
    folder = Path('flight-6').resolve()
    folder.mkdir(exist_ok=True)
    for index, (name, start, target, travel, lens) in enumerate(shots):
        camera = scene.camera.copy()
        camera.data = scene.camera.data.copy()
        camera.animation_data_clear()
        camera.name = 'Flight / ' + name
        camera.data.lens = lens
        scene.collection.objects.link(camera)
        first = index * frames + 1
        scene.timeline_markers.new(name, frame=first).camera = camera
        for fraction in (0, 1):
            camera.location = Vector(start) + Vector(travel) * fraction
            camera.rotation_euler = (Vector(target) + Vector(travel)*fraction*.62 - camera.location).to_track_quat('-Z','Y').to_euler()
            for prop in ('location','rotation_euler'):
                camera.keyframe_insert(data_path=prop, frame=first+fraction*(frames-1))
        for curve in camera.animation_data.action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        for step in range(steps+1):
            output = folder / f'{index}-{step}.png'
            if output.exists():
                continue
            scene.frame_set(first + round(step*(frames-1)/steps))
            scene.camera = camera
            scene.render.filepath = str(output)
            bpy.ops.render.render(write_still=True)
    scene.frame_set(1)
    scene.render.filepath = '//frames/'
    for image in bpy.data.images:
        if image.packed_file:
            image.filepath = '//' + Path(image.filepath).name
            for packed in image.packed_files:
                packed.filepath = image.filepath
    scene.cycles.samples = 24
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path('San Francisco - Flight.blend').resolve()), compress=True)
