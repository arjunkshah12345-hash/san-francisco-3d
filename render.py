import os, sys, bpy

pacific=int(sys.argv[3])>=10
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('San Francisco - Pacific.blend' if pacific else 'San Francisco - Golden Hour.blend'))
scene=bpy.context.scene
print('Faces:',sum(len(obj.data.polygons) for obj in scene.objects if obj.type=='MESH'),flush=True)
assert bpy.data.images['Peninsula.jpg' if pacific else 'bay.png'].packed_file
scene.render.resolution_percentage=int(sys.argv[1]);scene.cycles.samples=int(sys.argv[2])
if os.getenv('METAL')=='1':
    settings=bpy.context.preferences.addons['cycles'].preferences
    settings.compute_device_type='METAL'
    for device in settings.get_devices_for_type('METAL'):device.use=device.type=='METAL'
    scene.cycles.device='GPU'
for number in sys.argv[3:]:
    scene.camera=next(obj for obj in scene.objects if obj.type=='CAMERA' and obj.name.startswith(number))
    scene.render.filepath=os.path.abspath(scene.camera.name+'.png')
    bpy.ops.render.render(write_still=True)
