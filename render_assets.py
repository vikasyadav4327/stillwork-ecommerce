"""Original Stillwork product concepts. Blender 4.x; all geometry/materials generated.
Run: blender -b -t 4 --python render_assets.py -- hero|products|all
Images are fictional product renders; no external textures, stock, fonts or brands.
"""
import bpy, math, os, sys
from mathutils import Vector
from pathlib import Path

OUT=Path(__file__).resolve().parent/'assets'
OUT.mkdir(exist_ok=True)
def mat(name,col,rough=.5,metal=0,noise=0,scale=65):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    if noise:
        tex=nd.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=scale;tex.inputs["Detail"].default_value=2.5
        ramp=nd.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].position=.14;ramp.color_ramp.elements[0].color=(*(x*.76 for x in col),1)
        ramp.color_ramp.elements[1].position=.87;ramp.color_ramp.elements[1].color=(*(min(1,x*1.25) for x in col),1)
        lk.new(tex.outputs["Fac"],ramp.inputs["Fac"]);lk.new(ramp.outputs["Color"],p.inputs["Base Color"])
        bump=nd.new("ShaderNodeBump");bump.inputs["Strength"].default_value=noise;bump.inputs["Distance"].default_value=.018;lk.new(tex.outputs["Fac"],bump.inputs["Height"]);lk.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m
def paint(obj,m):
    obj.data.materials.append(m);return obj
def bevel(o,w=.05,n=4):
    mod=o.modifiers.new('Soft machined edges','BEVEL');mod.width=w;mod.segments=n
    mod=o.modifiers.new('Smooth corner normals','WEIGHTED_NORMAL')
    return o
def box(name,loc,size,m,r=.03):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    paint(o,m)
    if r:bevel(o,r)
    return o
def cyl(name,loc,r,d,m,b=.025,verts=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=loc);o=bpy.context.object;o.name=name;paint(o,m)
    if b:bevel(o,b)
    for f in o.data.polygons:f.use_smooth=True
    return o
def tube(name,pts,r,m):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=20;c.bevel_depth=r;c.bevel_resolution=5
    sp=c.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for b,pt in zip(sp.bezier_points,pts):b.co=pt;b.handle_left_type='AUTO';b.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);paint(o,m);return o
def profile(name,loc,rings,m,rib=0,teeth=22):
    # Lathed profile with optional repeating flutes. Each ring is (height, radius).
    n=132;v=[];f=[]
    for z,r in rings:
        for i in range(n):
            a=2*math.pi*i/n;rr=r*(1+rib*math.cos(teeth*a))
            v.append((loc[0]+rr*math.cos(a),loc[1]+rr*math.sin(a),loc[2]+z))
    for j in range(len(rings)-1):
        for i in range(n):
            q=j*n+i;q2=j*n+(i+1)%n;f.append((q,q2,q2+n,q+n))
    msh=bpy.data.meshes.new(name);msh.from_pydata(v,[],f);msh.update();o=bpy.data.objects.new(name,msh);bpy.context.collection.objects.link(o);paint(o,m)
    for p in msh.polygons:p.use_smooth=True
    mod=o.modifiers.new('Round lip','BEVEL');mod.width=.006;mod.segments=2
    return o
def lamp(x,y,z,finish,s=1):
    cyl('Weighted round lamp base',(x+.42*s,y,z+.085*s),.39*s,.17*s,finish,.045*s)
    pts=[(x+.56*s,y,z+.13*s),(x+.56*s,y,z+1.28*s),(x+.52*s,y,z+1.6*s),(x+.35*s,y,z+1.74*s),(x+.10*s,y,z+1.72*s),(x-.11*s,y,z+1.57*s),(x-.15*s,y,z+1.48*s)]
    tube('Continuous bent steel arm',pts,.041*s,finish)
    rings=[]
    # hemisphere from small cap to flared bottom, reversed inner taper
    for j in range(24):
        t=j/23*math.pi/2
        rings.append((.30*s*math.cos(t),max(.012,.38*math.sin(t))*s))
    for j in range(23,-1,-1):
        t=j/23*math.pi/2
        rings.append((.29*s*math.cos(t),max(.009,.365*math.sin(t))*s))
    profile('Spun hemispherical steel shade',(x-.15*s,y,z+1.22*s),rings,finish)
    cream=mat('Warm frosted diffuser',(.8,.65,.36),.37)
    p=cream.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.64,.22,1);p.inputs['Emission Strength'].default_value=.55
    cyl('Recessed frosted diffuser',(x-.15*s,y,z+1.235*s),.35*s,.016*s,cream,.009*s)
    cable=mat('Charcoal fabric cable',(.045,.045,.037),.82)
    tube('Power cable',[(x+.75*s,y+.04*s,z+.07*s),(x+.95*s,y+.11*s,z+.024*s),(x+1.20*s,y+.28*s,z+.012*s)],.013*s,cable)
def cup(x,y,z,finish,s=1):
    rings=[(.0,.17),(.015,.205),(.045,.225),(.58,.225),(.61,.223),(.625,.212),(.624,.19),(.60,.185),(.075,.18),(.065,.003)]
    profile('Fluted slip-cast ceramic cup',(x,y,z),[(h*s,r*s) for h,r in rings],finish,.075,22)
def notebook(x,y,z,finish,s=1,rot=0):
    paper=mat('Cream paper grain',(.76,.73,.60),.82,.0,.12,140)
    objs=[box('Notebook back board',(x,y,z+.035*s),(.71*s,.96*s,.055*s),finish,.027*s),
          box('Page block',(x+.012*s,y,z+.115*s),(.66*s,.91*s,.13*s),paper,.013*s),
          box('Cloth front board',(x,y,z+.211*s),(.71*s,.96*s,.051*s),finish,.027*s)]
    for i in range(8):
        line=box('Subtle folio edge',(x+.344*s,y,z+(.063+i*.014)*s),(.01*s,.83*s,.0024*s),mat('Paper fibres '+str(i),(.54,.51,.42),.9),.001)
        objs.append(line)
    bookmark=box('Ribbon marker',(x+.04*s,y-.50*s,z+.022*s),(.038*s,.20*s,.012*s),finish,.005*s);objs.append(bookmark)
    for o in objs:
        p=Vector((o.location.x-x,o.location.y-y,0));o.location.x=x+p.x*math.cos(rot)-p.y*math.sin(rot);o.location.y=y+p.x*math.sin(rot)+p.y*math.cos(rot);o.rotation_euler.z=rot
def felt(x,y,z,finish,s=1):
    box('Soft rectangular felt pad',(x,y,z+.028*s),(2.36*s,1.38*s,.056*s),finish,.093*s)
def tray(x,y,z,finish,s=1):
    # Elliptical shallow bowl profile, scaled to rounded oval catchall.
    rings=[(.005,.42),(.018,.50),(.05,.58),(.17,.66),(.23,.63),(.235,.59),(.19,.55),(.075,.49),(.06,.45),(.06,.005)]
    o=profile('Cast ceramic catchall',(0,0,0),[(a*s,b*s) for a,b in rings],finish);o.scale.y=.62;o.location=(x,y,z)
def clock(x,y,z,finish,s=1):
    # face toward -Y. Arch shell constructed solid mesh from half-circle plus vertical shoulders.
    points=[(-.40,0),(.40,0),(.40,.60)]
    for i in range(41):
        th=i*math.pi/40;points.append((.40*math.cos(th),.60+.40*math.sin(th)))
    points.append((-.40,0))
    pts=[(x+a*s,y+b*s,z+c*s) for b in (-.12,.12) for a,c in points]
    n=len(points);faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    msh=bpy.data.meshes.new('Clock arch');msh.from_pydata(pts,[],faces);msh.update();o=bpy.data.objects.new('Arch clock case',msh);bpy.context.collection.objects.link(o);paint(o,finish);bevel(o,.025*s)
    ivory=mat('Ivory dial',(.85,.82,.70),.8);ink=mat('Dark clock hands',(.04,.047,.034),.45)
    disk=cyl('Recessed clock face',(x,y-.129*s,z+.55*s),.32*s,.023*s,ivory,.008*s);disk.rotation_euler.x=math.pi/2
    for i in range(12):
        a=i*math.pi/6;o=box('Minute index',(x+.27*s*math.sin(a),y-.148*s,z+.55*s+.27*s*math.cos(a)),(.012*s,.008*s,.044*s if i%3==0 else .026*s),ink,.002*s);o.rotation_euler.y=a
    for a,L in ((-.62,.16),(1.1,.23)):
        o=box('Clock hand',(x+.5*L*s*math.sin(a),y-.163*s,z+.55*s+.5*L*s*math.cos(a)),(.025*s,.009*s,L*s),ink,.006*s);o.rotation_euler.y=a
    o=cyl('Hand pivot',(x,y-.169*s,z+.55*s),.025*s,.015*s,ink,.003*s);o.rotation_euler.x=math.pi/2
def cable(x,y,z,finish,s=1):
    base=box('Weighted cable rest',(x,y,z+.11*s),(.64*s,.31*s,.22*s),finish,.08*s)
    for dx in (-.16,.16):
        # cut cable slot through top.
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.058*s,depth=.48*s,location=(x+dx*s,y,z+.23*s),rotation=(math.pi/2,0,0));cut=bpy.context.object
        mod=base.modifiers.new('Cable channel','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cut
        bpy.context.view_layer.objects.active=base;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
def bookend(x,y,z,finish,s=1):
    for off in (-.42,.42):
        box('Solid bookend foot',(x+off*s,y,z+.037*s),(.64*s,.49*s,.074*s),finish,.045*s)
        # thick inverted U-shaped sculptural loop
        pts=[(x+(off-.22)*s,y,z+.055*s),(x+(off-.22)*s,y,z+.56*s),(x+(off-.16)*s,y,z+.68*s),(x+off*s,y,z+.73*s),(x+(off+.16)*s,y,z+.68*s),(x+(off+.22)*s,y,z+.56*s),(x+(off+.22)*s,y,z+.055*s)]
        tube('Sculpted loop',pts,.092*s,finish)

def camera(loc,target,scale):
    bpy.ops.object.camera_add(location=loc);o=bpy.context.object;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();o.data.type='ORTHO';o.data.ortho_scale=scale;bpy.context.scene.camera=o
def area(name,loc,target,power,size,col=(1,1,1),shape='DISK'):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();o.data.energy=power;o.data.shape=shape;o.data.size=size;o.data.color=col
def reset(width,height):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.use_denoising=False;sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.resolution_x=width;sc.render.resolution_y=height;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=88
    sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.8,.77,.69,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.18
    sc.view_settings.view_transform='AgX'
def render(path):
    bpy.context.scene.render.filepath=str(OUT/path);bpy.ops.render.render(write_still=True)
def hero():
    reset(1440,900)
    plaster=mat('Warm limestone plaster',(.72,.65,.50),.86,0,.13,14)
    oak=mat('Oak desktop',(.40,.235,.105),.64,0,.11,14)
    # Directional procedural oak grain as a stretched noise.
    nd=oak.node_tree.nodes;lk=oak.node_tree.links
    tex=next(n for n in nd if n.type=='TEX_NOISE');coord=nd.new('ShaderNodeTexCoord');mapping=nd.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.26,8,2);lk.new(coord.outputs['Generated'],mapping.inputs[0]);lk.new(mapping.outputs[0],tex.inputs['Vector'])
    box('Backdrop wall',(0,2.05,1.35),(12,.12,7),plaster,.05)
    box('Desktop slab',(0,.05,-.095),(5.7,3.8,.19),oak,.065)
    feltmat=mat('Oat wool felt',(.56,.51,.40),.94,0,.28,170)
    felt(.1,-.43,0,feltmat,1.42)
    sage=mat('Olive powder coat',(.14,.20,.087),.35,.14,.17,100)
    lamp(.92,.44,0,sage,1.15)
    chalk=mat('Warm chalk stoneware',(.74,.68,.55),.42,0,.17,125)
    cup(-.09,.26,.055,chalk,.98)
    # pencils made from natural material, tipped graphites
    wood=mat('Unlacquered cedar',(.62,.37,.15),.56);graphite=mat('Graphite',(.055,.043,.034),.65)
    for j,(ox,oy,ang) in enumerate([(-.09,.02,-.12),(.07,.04,.08),(-.02,-.06,.18)]):
        o=cyl('Cedar pencil',(-.09+ox,.26+oy,.57+j*.05),.024,.79,wood,.003,12);o.rotation_euler.y=ang
        bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.024,radius2=.004,depth=.10,location=(-.09+ox+math.sin(ang)*.42,.26+oy,.99+j*.05));o=bpy.context.object;paint(o,graphite);o.rotation_euler.y=ang
    moss=mat('Moss cloth linen',(.135,.21,.095),.77,0,.24,180)
    notebook(-.76,-.73,.075,moss,1.05,-.17)
    camera((3.6,-7.8,3.52),(.10,.04,1.00),5.1)
    area('Large afternoon window',(-3.6,-3.5,5.2),(0,0,0),1250,3.0,(1,.84,.65))
    area('Soft reflected light',(3.5,-.2,3.7),(0,0,.4),280,3.2,(.85,.91,1))
    area('Rear separation',(-.5,1.3,3.3),(0,0,.4),140,2.0,(1,.87,.70))
    render('hero-v3.jpg')
def products():
    palette={'sage':(.19,.27,.13),'ink':(.045,.062,.058),'sand':(.63,.52,.34),'forest':(.10,.19,.11),'chalk':(.75,.70,.58),'terra':(.55,.25,.16),'oat':(.64,.54,.38),'clay':(.47,.23,.145),'olive':(.25,.29,.11),'moss':(.15,.24,.11),'charcoal':(.085,.105,.10)}
    groups=[('lamp',lamp,['sage','ink'],1.45,2.65),('mat',felt,['sand','forest'],.12,3.25),('cup',cup,['chalk','terra'],.40,1.2),('tray',tray,['oat','clay'],.10,1.83),('clock',clock,['olive','chalk'],.52,1.6),('notebook',notebook,['moss','ink'],.12,1.42),('cable',cable,['sand','charcoal'],.15,1.11),('bookends',bookend,['sand','ink'],.38,2.15)]
    for variant_index in (0,1):
        for name,make,colors,height,scale in groups:
            color=colors[variant_index]
            reset(720,720)
            bpy.context.scene.cycles.samples=20
            bpy.context.scene.cycles.max_bounces=3
            floor=mat('Studio warm limestone',(.66,.61,.50),.88,0,.08,25);box('Continuous studio sweep',(0,0,-.055),(200,200,.1),floor,.0)
            finish=mat('Original '+color+' material',palette[color],.36 if name in ('lamp','cup','tray','clock') else .72,.12 if name=='lamp' else 0,.20 if name in ('notebook','mat','cup') else .08,145)
            make(0,0,0,finish)
            target=(.15 if name=='lamp' else 0,0,height if name!='lamp' else .89);camera((3.4,-6.5,3.4),target,scale)
            area('Softbox from left',(-3,-4,5),(0,0,0),750,3.0,(1,.88,.76));area('Right fill',(3,-1,4),(0,0,0),250,4.0,(.94,.95,1));area('Separation',(1,3,4),(0,0,0),300,2.0,(1,.88,.75))
            render(f'{name}-{color}.jpg')
if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'all'
    if mode in ('hero','all'):hero()
    if mode in ('products','all'):products()
