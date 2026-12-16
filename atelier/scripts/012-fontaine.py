"""FONTAINE: deterministic shingled willow, no random coverage search.
Units: metres. Local GLB and Blender scene share the same mesh.
"""
import math
import json
from pathlib import Path
import bpy
from mathutils import Vector

VIEWS = ["three_quarters", "side", "top"]
TAU = 2 * math.pi
# Upright cathedral, 12 m diameter, crown 10.5 m high.
R, H, SPRING, HEM = 6.0, 10.5, 5.1, 0.42
LEAF_LENGTH, LEAF_WIDTH = .24, .062
# Core of lanceolate polygon covers 64% length, 78% width.
# Spacing is smaller than this core; staggered second skin closes seams.
PITCH_U, PITCH_V, DEPTH = .043, .145, .028

def material(name, rgba):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgba
    p.inputs["Roughness"].default_value = .76
    return m

class Mesh:
    def __init__(self):
        self.v, self.f, self.mi = [], [], []
    def face(self, indices, mat):
        self.f.append(indices)
        self.mi.append(mat)
    def tube(self, points, radii, sides, mat):
        pts = [Vector(p) for p in points]
        base = len(self.v)
        for i,p in enumerate(pts):
            t = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            a = t.cross(Vector((0,0,1)))
            if a.length < .001:
                a = t.cross(Vector((1,0,0)))
            a.normalize()
            b = t.cross(a).normalized()
            for j in range(sides):
                angle = TAU*j/sides
                self.v.append(tuple(p+radii[i]*(a*math.cos(angle)+b*math.sin(angle))))
        for i in range(len(pts)-1):
            for j in range(sides):
                a=base+i*sides+j
                b=base+i*sides+(j+1)%sides
                self.face((a,b,b+sides,a+sides),mat)
        self.face(tuple(base+j for j in reversed(range(sides))),mat)
        self.face(tuple(base+(len(pts)-1)*sides+j for j in range(sides)),mat)
    def leaf(self,p,u,v,n,length,width,mat):
        # Six-sided lanceolate blade with a raised midrib, eight triangles.
        # Long direction follows hanging curtain; core is intentionally wide.
        base=len(self.v)
        outline=[(0,-.5),(.5,-.32),(.44,.32),(0,.5),(-.44,.32),(-.5,-.32)]
        for x,y in outline:
            self.v.append(tuple(p+u*(x*width)+v*(y*length)))
        self.v.append(tuple(p+n*.008))
        for j in range(6):
            self.face((base+j,base+(j+1)%6,base+6),mat)
    def object(self,name,mats):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        me.update()
        obj=bpy.data.objects.new(name,me)
        bpy.context.collection.objects.link(obj)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index",self.mi)
        return obj

# Surface meridian, arc-length sampled: skirt then elliptical dome.
def profile():
    points=[]
    for i in range(101):
        t=i/100
        z=HEM+(SPRING-HEM)*t
        r=R*(.94+.06*math.sin(t*math.pi/2))
        points.append((r,z))
    for i in range(1,161):
        a=math.pi*.5*i/160
        points.append((R*math.cos(a),SPRING+(H-SPRING)*math.sin(a)))
    arc=[0.]
    for a,b in zip(points,points[1:]):
        arc.append(arc[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    return points,arc

P, S = profile()
def meridian(s):
    import bisect
    s=max(0.,min(S[-1],s))
    i=max(0,min(len(S)-2,bisect.bisect_right(S,s)-1))
    f=(s-S[i])/(S[i+1]-S[i])
    r,z=P[i]; rr,zz=P[i+1]
    return r+(rr-r)*f,z+(zz-z)*f,(rr-r)/(S[i+1]-S[i]),(zz-z)/(S[i+1]-S[i])

def surface(s,a,depth=0.):
    r,z,dr,dz=meridian(s)
    # Smooth, deterministic curtain scallops; no independent random holes.
    ripple=.11*(r/R)*math.sin(19*a+z*.23)+.055*(r/R)*math.sin(31*a-z*.35)
    c,si=math.cos(a),math.sin(a)
    n=Vector((dz*c,dz*si,-dr)).normalized()
    u=Vector((-si,c,0))
    v=n.cross(u).normalized()
    p=Vector(((r+ripple)*c,(r+ripple)*si,z))+depth*n
    return p,u,v,n

def camera(name,loc,target):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=loc
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    data.lens=24
    return obj

def build(output_dir):
    output_dir=Path(output_dir)
    bark=material("Ecorce brun gris",(.19,.105,.062,1))
    greens=[material("Feuille "+str(i),c) for i,c in enumerate([
        (.14,.29,.065,1),(.21,.38,.09,1),(.29,.44,.13,1),(.105,.23,.055,1)])]
    wood=Mesh()
    wood.tube([(0,0,0),(.08,-.05,1.5),(.17,.06,3.4),(.1,.09,5.3),(0,0,7.4),(0,0,8.8)],
              [.54,.44,.36,.28,.13,.035],12,0)
    for j in range(13):
        a=TAU*j/13
        c,si=math.cos(a),math.sin(a)
        wood.tube([(0,0,4.5+.1*(j%4)),(1.25*c,1.25*si,7.6),
                   (3*c,3*si,9),(4.8*c,4.8*si,7.8),(5.8*c,5.8*si,5.1)],
                  [.21,.15,.10,.055,.012],8,0)
    # Continuous peripheral shoots carry the leaf rows, kept out of the nave.
    # 1 shoot for roughly 4 leaf columns, following the shell from hem to apex.
    nshoot=math.ceil(TAU*R/(4*PITCH_U))
    for j in range(nshoot):
        a=TAU*j/nshoot
        pts=[]
        for k in range(15):
            s=.10+(S[-1]-.35)*k/14
            p,*_=surface(s,a,-.043)
            pts.append(p)
        wood.tube(pts,[.003+.004*k/14 for k in range(15)],4,0)
    wood.object("FONTAINE | bois", [bark])
    leaves=Mesh()
    total=0
    for layer in range(2):
        # Offset by half a row and half a circumferential cell.
        s=.02+layer*PITCH_V*.5
        row=0
        while s<S[-1]-.045:
            r,_,_,_=meridian(s)
            # Circumference upper bound includes scallop margin.
            count=max(6,math.ceil(TAU*(r+.17)/PITCH_U))
            phase=(.5*(row%2)+.5*layer)
            for j in range(count):
                a=TAU*(j+phase)/count
                p,u,v,n=surface(s,a,-layer*DEPTH)
                # Small deterministic lean, never a random site.
                tilt=.045*math.sin(7*a+row*.27)
                uu=u*math.cos(tilt)+v*math.sin(tilt)
                vv=v*math.cos(tilt)-u*math.sin(tilt)
                leaves.leaf(p,uu,vv,n,LEAF_LENGTH,LEAF_WIDTH,(j+row+layer)%4)
                total+=1
            s+=PITCH_V
            row+=1
    # Close the small coordinate singularity at the crown with overlapping blades.
    for j in range(32):
        a=TAU*j/32
        p,u,v,n=surface(S[-1]-.055,a,-.012)
        leaves.leaf(p,u,v,n,LEAF_LENGTH,LEAF_WIDTH,j%4)
        total+=1
    leaf_obj=leaves.object("FONTAINE | feuilles en quinconce",greens)
    scene=bpy.context.scene
    scene.camera=camera("EXTERIEUR",(15,-17,7),(0,0,5))
    camera("CATHEDRALE",(0,-3,1.65),(0,3,6))
    camera("INTERIEUR HORIZONTAL",(1,-3,1.65),(1,5,1.65))
    camera("VOUTE",(0,-2,1.65),(0,0,9))
    # Only the tree is exported; cameras and preview machinery are excluded.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in scene.objects:
        if obj.type=="MESH":
            obj.select_set(True)
    bpy.context.view_layer.objects.active=leaf_obj
    bpy.ops.export_scene.gltf(filepath=str(output_dir/"FONTAINE.glb"),export_format="GLB",use_selection=True)
    bpy.ops.object.select_all(action="DESELECT")
    leaf_obj.select_set(True)
    triangles=sum(len(f)-2 for f in leaves.f)+sum(len(f)-2 for f in wood.f)
    if triangles>10_000_000:
        raise RuntimeError("Plafond de 10M triangles depasse")
    (output_dir/"fontaine_geometry.json").write_text(json.dumps({
        "leaves":total,"triangles":triangles,"height_m":H,"diameter_m":2*R,
        "pitch_u_m":PITCH_U,"pitch_v_m":PITCH_V,"layer_depth_m":DEPTH,
        "coverage":"deterministic local overlap; curved-surface and oblique-ray global closure not certified",
        "source":"FONTAINE.glb uses same meshes as the blend"
    },indent=2),encoding="utf-8")
