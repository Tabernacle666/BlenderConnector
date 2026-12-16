"""FONTAINE v2: Salix-inspired recursive architecture and biased leaf coverage.
Original implementation inspired by Weber & Penn (SIGGRAPH 1995), not a
literal port or a calibrated biological age model. No artificial foliage shell.
"""
import math
import json
import random
from pathlib import Path
import bpy
from mathutils import Vector

VIEWS = ["three_quarters", "side", "top"]
TAU = math.tau
GOLDEN = math.pi*(3-math.sqrt(5))
UP = Vector((0,0,1))
SEED = 43671
HEIGHT = 13.0
AGE_CLASS = "mature"
rng = random.Random(SEED)

def v(x,y,z): return Vector((x,y,z))
def radial(a): return v(math.cos(a),math.sin(a),0)
def mix(a,b,t): return a*(1-t)+b*t
def cubic(a,b,c,d,t):
    u=1-t
    return a*u**3+b*3*u*u*t+c*3*u*t*t+d*t**3
def bez(a,b,c,d,n):
    return [cubic(a,b,c,d,i/n) for i in range(n+1)]
def along(points,t):
    x=max(0,min(1,t))*(len(points)-1)
    i=min(len(points)-2,int(x))
    return mix(points[i],points[i+1],x-i),(points[i+1]-points[i]).normalized()
def frame(t):
    a=t.cross(UP)
    if a.length<.001: a=t.cross(v(1,0,0))
    a.normalize()
    return a,t.cross(a).normalized()

def material(name,c,roughness):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Roughness"].default_value=roughness
    return m

class Mesh:
    def __init__(self): self.verts=[]; self.faces=[]; self.indices=[]
    def face(self,f,m): self.faces.append(f); self.indices.append(m)
    def tube(self,points,r0,r1,sides,m=0,flare=0):
        b=len(self.verts)
        n=len(points)-1
        prev=None
        for i,p in enumerate(points):
            t=(points[min(i+1,n)]-points[max(i-1,0)]).normalized()
            if prev is None: a,_=frame(t)
            else:
                a=prev-t*prev.dot(t)
                if a.length<.001: a,_=frame(t)
                else: a.normalize()
            prev=a
            c=t.cross(a).normalized()
            u=i/n
            rr=r1+(r0-r1)*(1-u)**1.12
            for j in range(sides):
                theta=TAU*j/sides
                r=rr*(1+flare*(1-u)**3*math.sin(5*theta+u*3))
                self.verts.append(tuple(p+r*(a*math.cos(theta)+c*math.sin(theta))))
        for i in range(n):
            for j in range(sides):
                x=b+i*sides+j; y=b+i*sides+(j+1)%sides
                self.face((x,y,y+sides,x+sides),m)
        self.face(tuple(b+j for j in reversed(range(sides))),m)
        self.face(tuple(b+n*sides+j for j in range(sides)),m)
    def leaf(self,base,d,w,L,W,m):
        # Root is at the petiole's end; the petiole itself meets a living twig.
        b=len(self.verts)
        n=d.cross(w).normalized()
        # narrow lanceolate leaf, cambered midrib, asymmetric tip
        for x,y,z in [(0,0,0),(-.33,.20,0),(-.5,.43,0),(-.26,.73,0),
                      (.055,1,0),(.30,.72,0),(.46,.42,0),(.28,.19,0),
                      (0,.43,.11)]:
            self.verts.append(tuple(base+w*(x*W)+d*(y*L)+n*(z*W)))
        for j in range(8): self.face((b+j,b+(j+1)%8,b+8),m)
    def make(self,name,mats,smooth=False):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.faces)
        me.update()
        o=bpy.data.objects.new(name,me)
        bpy.context.collection.objects.link(o)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set("material_index",self.indices)
        if smooth: me.polygons.foreach_set("use_smooth",[True]*len(self.faces))
        self.verts.clear(); self.faces.clear(); self.indices.clear()
        return o

def camera(name,loc,target):
    d=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,d)
    bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    d.lens=24
    return o

def build(output_dir):
    rng.seed(SEED)
    out=Path(output_dir)
    bark=material("Salix | ecorce",(.185,.125,.080),.89)
    young=material("Salix | jeunes rameaux",(.25,.24,.105),.78)
    colors=[(.16,.30,.052),(.20,.36,.073),(.24,.40,.084),(.29,.44,.105),
            (.12,.255,.048),(.34,.46,.13),(.19,.33,.075)]
    greens=[material("Salix | feuille "+str(i),c,.68) for i,c in enumerate(colors)]
    wood, foliage=Mesh(),Mesh()
    counts={"primary":0,"secondary":0,"pendants":0,"laterals":0,"leaves":0}
    trunk=bez(v(0,0,0),v(-.35,.16,3.8),v(.45,-.35,7.3),v(.0,.1,10.8),20)
    wood.tube(trunk,.72,.075,18,0,.18)
    # Buttress roots blend into the trunk.
    for j in range(8):
        a=j*TAU/8+rng.uniform(-.15,.15)
        r=radial(a)
        wood.tube(bez(v(0,0,.48),r*.48+v(0,0,.35),r*1.15+v(0,0,.04),
                      r*rng.uniform(1.4,2.0)+v(0,0,-.025),6),.24,.035,9)
    def leaf_spray(points,phase,shade,density=1.0):
        # Arc-length spacing, alternate leaf azimuths; bias wide face toward
        # radial sightlines, while allowing inclination and roll variation.
        lengths=[0.]
        for a,b in zip(points,points[1:]): lengths.append(lengths[-1]+(b-a).length)
        length=lengths[-1]
        pitch=.046/density
        pos=pitch*(.3+.5*(phase%1))
        seg=0; i=0
        while pos<length-.02:
            while seg<len(lengths)-2 and lengths[seg+1]<pos: seg+=1
            f=(pos-lengths[seg])/max(1e-8,lengths[seg+1]-lengths[seg])
            p=mix(points[seg],points[seg+1],f)
            t=(points[seg+1]-points[seg]).normalized()
            outward=v(p.x,p.y,0)
            if outward.length<.01: outward=v(1,0,0)
            outward.normalize()
            side=UP.cross(outward).normalized()
            sign=1 if (i+int(phase*2))%2 else -1
            # Spiral phyllotaxis softened toward useful transverse directions.
            az=phase*TAU+i*GOLDEN
            A,B=frame(t)
            natural=A*math.cos(az)+B*math.sin(az)
            spread=side*sign*.67+natural*.33
            direction=(t*.76+spread*.74+v(0,0,-.18)).normalized()
            # Broad leaf normal is biased radially, not forced onto a shell.
            desired=(outward*.70+natural*.30+UP*rng.uniform(-.38,.38)).normalized()
            w=desired.cross(direction)
            if w.length<.01: w,_=frame(direction)
            else: w.normalize()
            roll=rng.uniform(-.48,.48)
            w=(w*math.cos(roll)+direction.cross(w)*math.sin(roll)).normalized()
            # Petiole is a thin real stem from twig to blade.
            petiole=(spread*.76+t*.24).normalized()
            q=p+petiole*.018
            # small triangle strip, cheap and physically connected
            b=len(foliage.verts); e=w*.0014
            foliage.verts.extend([tuple(p-e),tuple(p+e),tuple(q+e),tuple(q-e)])
            foliage.face((b,b+1,b+2,b+3),shade)
            L=rng.uniform(.105,.185); W=L*rng.uniform(.17,.23)
            m=shade if rng.random()<.78 else rng.randrange(len(greens))
            foliage.leaf(q,direction,w,L,W,m)
            counts["leaves"]+=1
            i+=1; pos+=pitch*rng.uniform(.83,1.17)
    def pendant(start,a,length,phase,shade,inner=False):
        counts["pendants"]+=1
        r=radial(a); side=UP.cross(r)
        drift=rng.uniform(.15,.65)
        sway=rng.uniform(-.55,.55)
        drop=min(length,max(.35,start.z-rng.uniform(.25,1.6)))
        end=start+r*drift+side*sway-UP*drop
        # Cubic branch gravity: initially extends out, then hangs vertically.
        pts=bez(start,start+r*.34+side*sway*.35+UP*.12,
                end-r*.08+UP*drop*.34,end,max(7,int(drop*3)))
        wood.tube(pts,.014 if drop>2 else .009,.0014,5,1)
        leaf_spray(pts,phase,shade,1.12)
        # Real child twigs placed along different lengths, interleaving
        # neighboring curtains instead of making rows on an envelope.
        for k in range(max(2,min(9,int(drop*1.9)))):
            f=(k+.5+phase*.25)/max(2,min(9,int(drop*1.9)))
            p,t=along(pts,min(.94,f))
            s=1 if (k+int(phase*2))%2 else -1
            ll=rng.uniform(.32,.88)*(1-.32*f)
            tangent=side*s*rng.uniform(.32,.68)+r*rng.uniform(-.22,.25)
            tip=p+tangent*ll-UP*ll*.82
            if tip.z<.18: tip.z=.18
            twig=bez(p,p+tangent*ll*.52+UP*.06,tip+UP*ll*.22,tip,4)
            wood.tube(twig,.0035,.0007,4,1)
            leaf_spray(twig,(phase+k*.618)%1,shade,1.13)
            counts["laterals"]+=1
    # Mature willow crown: multiple ascending scaffold limbs with
    # age/height-related taper and spreading, recurved secondary axes.
    # Golden-angle insertion avoids a radial spoke wheel.
    for j in range(17):
        a=j*GOLDEN+rng.uniform(-.18,.18)
        r=radial(a); side=UP.cross(r)
        t=.31+.60*j/16
        p,_=along(trunk,t)
        # Higher limbs are shorter, lower limbs spread broadly.
        reach=(6.8-2.7*(j/16)**1.5)*rng.uniform(.86,1.12)
        apex=min(HEIGHT-.25,p.z+rng.uniform(2.7,4.8))
        end=r*reach+side*rng.uniform(-.7,.7)+UP*(apex-rng.uniform(.8,2.2))
        branch=bez(p,p+r*reach*.19+UP*(apex-p.z)*.88,
                   r*reach*.75+UP*(apex+.4)+side*rng.uniform(-.8,.8),end,16)
        rr=.31*(1-.53*j/16)*rng.uniform(.84,1.14)
        wood.tube(branch,rr,.018,10,0,.04)
        counts["primary"]+=1
        for k in range(11):
            f=.24+.73*(k+.35)/11+rng.uniform(-.015,.015)
            q,tan=along(branch,f)
            # Alternate lateral growth, varied azimuth and length, taper
            # toward tip. No equally spaced global leaf coordinates.
            sign=1 if k%2 else -1
            aa=a+sign*rng.uniform(.35,.98)+rng.uniform(-.15,.15)
            rrvec=radial(aa)
            ll=rng.uniform(1.35,2.75)*(1-.34*f)
            dest=q+rrvec*ll+UP*rng.uniform(-.8,.8)
            secondary=bez(q,q+tan*.40+rrvec*ll*.25+UP*.48,
                          dest+UP*.55-rrvec*.28,dest,9)
            wood.tube(secondary,.045*(1-.38*f),.0045,7,0)
            counts["secondary"]+=1
            shade=rng.randrange(len(greens))
            # Start at different heights/depths. Only peripheral shoots reach
            # the ground; inner crown foliage terminates high above the nave.
            for h in range(12):
                g=.10+.87*(h+.35)/12+rng.uniform(-.013,.013)
                x,st=along(secondary,g)
                alpha=aa+(1 if h%2 else -1)*rng.uniform(.17,.74)
                radius=math.hypot(x.x,x.y)
                phase=(j*.618033+k*.381966+h*.618033)%1
                inner=radius<3.65
                # Preserve cathedral below 4.0 m inside the main scaffold.
                endz=rng.uniform(4.3,6.2) if inner else rng.uniform(.3,3.1)
                if not inner:
                    # Long and short curtain groups, not a common hem.
                    endz+=.65*math.sin(3*alpha+j*.7)
                    endz=max(.25,endz)
                length=max(.50,x.z-endz)*rng.uniform(.82,1.03)
                if inner: length=min(length,max(.45,x.z-4.0))
                pendant(x,alpha,length,phase,shade,inner)
            # Short crown foliage covers the ascending branch tips.
            pendant(dest,aa,rng.uniform(.65,1.7),.71,shade,True)
    total=sum(len(f)-2 for f in wood.faces)+sum(len(f)-2 for f in foliage.faces)
    if total>10_000_000: raise RuntimeError("10M triangle ceiling exceeded")
    woodobj=wood.make("FONTAINE | architecture ligneuse",[bark,young],True)
    leafobj=foliage.make("FONTAINE | feuillage botanique",greens)
    scene=bpy.context.scene
    scene.camera=camera("EXTERIEUR",(19,-22,8),(0,0,6))
    camera("CATHEDRALE",(1,-2.5,1.65),(0,3,6))
    camera("INTERIEUR HORIZONTAL",(1,-3,1.65),(1,5,1.65))
    camera("VOUTE",(0,-2.5,1.65),(0,0,10))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (woodobj,leafobj): obj.select_set(True)
    bpy.context.view_layer.objects.active=woodobj
    bpy.ops.export_scene.gltf(filepath=str(out/"FONTAINE.glb"),export_format="GLB",use_selection=True)
    bpy.ops.object.select_all(action="DESELECT")
    (out/"fontaine_geometry.json").write_text(json.dumps({
        **counts,"triangles":total,"seed":SEED,"age_class":AGE_CLASS,
        "model":"recursive curved scaffold, gravity-driven pendants, alternating phyllotaxis",
        "reference":"Weber & Penn 1995, Creation and Rendering of Realistic Trees",
        "occlusion":"radial leaf normal bias and staggered branch curtains; no numerical certification",
        "source":"same mesh objects in GLB and Blender"
    },indent=2),encoding="utf-8")
