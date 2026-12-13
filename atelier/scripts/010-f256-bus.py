"""OASIS F256 school bus - first complete authored prototype, metres, X right Y forward Z up."""
import bpy, bmesh, math, json, hashlib, subprocess, tarfile, shutil
from pathlib import Path
from mathutils import Vector, Quaternion

VIEWS = []
FRAME = 1
PIN = "ba332855f4896f7f697f02eaa0764cd5a53d3240"
PATCH = "patches/PATCH-026-F-Series-1994"
ROOT = Path(__file__).resolve().parents[2]
M, CACHE = {}, {}
PI = math.pi
COL = None
BODY = None
YF, YR, W, FL, EAVE, TOP = -1.78, -9.87, 1.22, 1.14, 2.80, 3.14
R = math.radians
def log(*s): print(*s, flush=True)

def git(repo,*args,**kw):
    return subprocess.run(["git","-C",str(repo),*args],check=True,**kw)
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def source():
    cache=ROOT/"local"/"atelier-source"/PIN
    cache.mkdir(parents=True,exist_ok=True)
    dest=cache/"F256.blend"
    manifest=cache/"archive.json"
    if dest.is_file() and manifest.is_file():
        data=json.loads(manifest.read_text("utf-8"))
        if digest(dest)==data["files"]["F256.blend"]:return dest
    candidates=[ROOT.parent/n for n in ("PooLabVR","PooLabVR-vehicules","OASIS-VEHICULES","OASIS-INTEGRATION")]
    repo=None
    for p in candidates:
        if p.is_dir():
            q=subprocess.run(["git","-C",str(p),"cat-file","-e",PIN+"^{commit}"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if q.returncode==0:repo=p;break
    if repo is None:
        repo=cache/"git"
        repo.mkdir(exist_ok=True)
        git(repo,"init","--bare",stdout=subprocess.DEVNULL)
        git(repo,"fetch","--depth=1","https://github.com/Tabernacle666/PooLabVR.git",PIN)
    data=json.loads(git(repo,"show",PIN+":"+PATCH+"/archive.json",stdout=subprocess.PIPE).stdout)
    manifest.write_text(json.dumps(data),encoding="utf-8")
    archive=cache/"chassis.tar.xz"
    log("Reconstitution F256 depuis",repo)
    with archive.open("wb") as f:
        for part in data["volumes"]:
            log("Volume",part)
            git(repo,"show",PIN+":"+PATCH+"/"+part,stdout=f)
    if digest(archive)!=data["sha256"]:raise ValueError("SHA256 archive Ford incorrect")
    with tarfile.open(archive,"r:xz") as t:
        matches=[m for m in t.getmembers() if m.isfile() and Path(m.name).name=="F256.blend"]
        if len(matches)!=1:raise ValueError("F256.blend absent ou ambigu")
        tmp=dest.with_suffix(".tmp")
        with t.extractfile(matches[0]) as a,tmp.open("wb") as b:shutil.copyfileobj(a,b)
        if digest(tmp)!=data["files"]["F256.blend"]:raise ValueError("SHA256 F256 incorrect")
        tmp.replace(dest)
    archive.unlink()
    return dest

def collection(name):
    global COL
    COL=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(COL)
def mat(n,c,metal=0,rough=.5,alpha=1,em=0):
    m=bpy.data.materials.new("BUS_"+n);m.diffuse_color=(*c,alpha);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    p.inputs["Alpha"].default_value=alpha
    if alpha<1:m.surface_render_method="DITHERED"
    if em:
        p.inputs["Emission Color"].default_value=(*c,1)
        p.inputs["Emission Strength"].default_value=em
    M[n]=m;return m
def place(n,mesh,p,parent=None,q=None):
    o=bpy.data.objects.new(n,mesh);COL.objects.link(o)
    if parent is not None:
        o.parent=parent
        o.location=parent.matrix_world.inverted()@Vector(p)
    else:o.location=p
    if q is not None:o.rotation_mode="QUATERNION";o.rotation_quaternion=q
    return o
def joint(n,p,parent=None,role="hinge",axis="Z",travel=0):
    o=place(n,None,p,parent);o.empty_display_size=.075
    o["role"]=role;o["axis"]=axis;o["travel"]=travel
    bpy.context.view_layer.update()
    return o
def mesh(n,v,f,m,bevel=0,smooth=False):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bevel:
        es=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>.35]
        if es:bmesh.ops.bevel(bm,geom=es,offset=bevel,segments=4,affect="EDGES",clamp_overlap=True)
    bm.to_mesh(me);bm.free();me.materials.append(M[m]);me.update()
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return me
def box(n,p,d,m,parent=None,b=.004):
    key=("box",tuple(round(x,5) for x in d),m,b)
    if key not in CACHE:
        x,y,z=[a/2 for a in d]
        v=[(i*x,j*y,k*z) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        CACHE[key]=mesh(n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,min(b,min(d)*.2))
    return place(n,CACHE[key],p,parent)
def cyl(n,p,r,h,m,parent=None,axis=(0,0,1),N=32):
    key=("cyl",round(r,6),round(h,6),m,N)
    if key not in CACHE:
        v=[(r*math.cos(2*PI*i/N),r*math.sin(2*PI*i/N),z) for z in (-h/2,h/2) for i in range(N)]
        f=[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
        CACHE[key]=mesh(n,v,f,m,min(.0015,r*.15,h*.15))
    return place(n,CACHE[key],p,parent,Vector((0,0,1)).rotation_difference(Vector(axis).normalized()))
def rod(n,a,b,r,m,parent=None,N=24):
    a,b=Vector(a),Vector(b)
    return cyl(n,(a+b)/2,r,(b-a).length,m,parent,b-a,N)
def bolt(p,axis,parent=None):
    cyl("Rivet",p,.007,.004,"zinc",parent,axis,16)
def span(n,x,y1,y2,z1,z2,m,parent=None,t=.035):
    if y2-y1>.002 and z2-z1>.002:return box(n,(x,(y1+y2)/2,(z1+z2)/2),(t,y2-y1,z2-z1),m,parent)
def panel(n,coords,depth,m,parent=None,axis="X",at=0):
    # coords in YZ for X-axis extrusion, XZ for Y-axis extrusion
    v=[((at+k,y,z) if axis=="X" else (y,at+k,z)) for k in (-depth/2,depth/2) for y,z in coords]
    N=len(coords);f=[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    # vertices in world bind coordinates; convert to parent local
    if parent is not None:
        inv=parent.matrix_world.inverted();v=[tuple(inv@Vector(x)) for x in v]
    o=place(n,mesh(n,v,f,m,.002), (0,0,0), None)
    if parent is not None:o.parent=parent;o.location=(0,0,0)
    return o
def rot(o,keys):
    o.rotation_mode="XYZ"
    for f,a in keys:o.rotation_euler.z=R(a);o.keyframe_insert(data_path="rotation_euler",frame=f)
def slide(o,delta):
    p=o.location.copy()
    for f,k in [(1,0),(181,0),(215,0),(245,1),(285,1),(315,0)]:
        o.location=p+Vector(delta)*k;o.keyframe_insert(data_path="location",frame=f)
    o.location=p
def label(n,txt,p,size,m,parent,normal="rear"):
    c=bpy.data.curves.new(n,"FONT");c.body=txt;c.align_x="CENTER";c.align_y="CENTER";c.size=size;c.extrude=.0007;c.materials.append(M[m])
    o=place(n,c,p,parent)
    # local text XY; normal +Z -> target
    o.rotation_mode="QUATERNION"
    if normal=="rear":o.rotation_quaternion=Quaternion((1,0,0),PI/2)
    elif normal=="front":o.rotation_quaternion=Quaternion((0,0,1),PI)@Quaternion((1,0,0),PI/2)
    elif normal=="left":o.rotation_quaternion=Quaternion((0,0,1),-PI/2)@Quaternion((1,0,0),PI/2)
    else:o.rotation_quaternion=Quaternion((0,0,1),PI/2)@Quaternion((1,0,0),PI/2)
    return o

def roof():
    collection("BUS 03 - Pavillon et nervures")
    N=48
    def profile(i):
        a=PI*i/N
        return (W*math.cos(a),EAVE+(TOP-EAVE)*math.sin(a))
    for j in range(12):
        a=YF+(YR-YF)*j/12;b=YF+(YR-YF)*(j+1)/12
        v=[];f=[]
        for y in (a,b):
            for i in range(N+1):
                x,z=profile(i);v.append((x,y,z))
        for i in range(N):f.append((i,i+1,i+N+2,i+N+1))
        me=mesh("Rolled roof sheet",v,f,"yellow")
        o=place("Roof skin %02d"%j,me,(0,0,0),BODY)
        mod=o.modifiers.new("Sheet gauge","SOLIDIFY");mod.thickness=.003
        for i in range(0,N,3):
            x,z=profile(i);bolt((x,a,z+.004),(x,0,z-EAVE),BODY)
        # inner formed steel bow, segmented continuous sweep
        for i in range(N):
            x,z=profile(i);u,vv=profile(i+1)
            rod("Roof bow",(x*.982,a,z-.025),(u*.982,a,vv-.025),.013,"ivory",BODY,12)
    # continuous front and rear end caps above the header
    for y in (YF,YR):
        outline=[profile(i) for i in range(N+1)]
        panel("Roof end cap",outline,.025,"yellow",BODY,"Y",y)
    for s in (-1,1):
        rod("Rain gutter",(s*W,YF,EAVE),(s*W,YR,EAVE),.022,"yellow",BODY)

def sidewall(s):
    x=s*W
    collection("BUS 04 - Flanc "+("G" if s<0 else "D"))
    front=YF-.86 if s>0 else YF
    back=YR
    # upper window header and lower sheet with real wheel aperture
    span("Header",x,back,YF,2.51,EAVE,"yellow",BODY,.044)
    span("Waist",x,back,front,FL,1.84,"yellow",BODY,.044)
    # skirt between frame floor and lower edge, split over the wheel
    center=-6.5024;radius=.60
    lo,hi=center-radius,center+radius
    for a,b in ((back,lo),(hi,front)):
        span("Skirt",x,a,b,.67,FL,"yellow",BODY,.04)
    for i in range(32):
        a=PI*i/32;b=PI*(i+1)/32
        ya=center+radius*math.cos(a);yb=center+radius*math.cos(b)
        za=.52+radius*math.sin(a);zb=.52+radius*math.sin(b)
        # opening extends into waist: waist bottom is moved above arch locally by floor
        if max(za,zb)<FL:
            panel("Wheel opening skin",[(ya,za),(yb,zb),(yb,FL),(ya,FL)],.04,"yellow",BODY,"X",x)
        rod("Wheel lip",(x+s*.022,ya,za),(x+s*.022,yb,zb),.016,"black",BODY,12)
    # window bays, real openings
    n=10 if s<0 else 9;pitch=(front-back)/n
    for i in range(n):
        hi=front-i*pitch;lo=hi-pitch;mid=(lo+hi)/2;ww=pitch-.074
        span("Pillar",x,lo,lo+.074,1.84,2.51,"yellow",BODY,.065)
        if i==0:span("End pillar",x,hi-.04,hi,1.84,2.51,"yellow",BODY,.065)
        for z in (1.865,2.19,2.485):
            box("Aluminium window rail",(x-s*.008,mid,z),(.052,ww,.035),"alum",BODY)
        for y in (mid-ww/2+.015,mid+ww/2-.015):
            box("Window jamb",(x, y,2.176),(.065,.032,.65),"alum",BODY)
        box("Fixed lower safety glass",(x-s*.008,mid,2.021),(.006,ww-.045,.285),"glass",BODY,.001)
        j=joint("BUS_WINDOW_%s_%02d"%("L" if s<0 else "R",i+1),(x-s*.025,mid,2.338),BODY,"slide","Z",-.285)
        box("Sliding upper safety glass",(x-s*.025,mid,2.338),(.006,ww-.045,.277),"glass",j,.001)
        for z in (2.193,2.478):box("Moving sash",(x-s*.025,mid,z),(.032,ww-.035,.025),"alum",j)
        for y in (mid-ww/2+.022,mid+ww/2-.022):
            box("Moving sash stile",(x-s*.025,y,2.338),(.032,.025,.292),"alum",j)
            box("Sash latch",(x-s*.055,y,2.207),(.028,.035,.038),"black",j)
        slide(j,(0,0,-.285))
        for z in (1.89,2.53):
            for y in (lo+.04,hi-.04):bolt((x+s*.025,y,z),(s,0,0),BODY)
    for z in (.88,1.57,1.79,2.73):
        if z==.88:
            for a,b in ((back,center-radius),(center+radius,front)):
                if b>a:box("Black rub rail",(x+s*.027,(a+b)/2,z),(.044,b-a,.055),"black",BODY)
        else:box("Black rub rail",(x+s*.027,(back+front)/2,z),(.044,front-back,.048),"black",BODY)
    for i in range(int((front-back)/.12)):
        y=front-.06-i*.12
        for z in (1.48,1.77,2.70):bolt((x+s*.027,y,z),(s,0,0),BODY)
    # cabin transition leaves the original Ford door and windshield intact
    if s<0:label("Fleet marking","SCHOOL BUS",(-W-.031,-4.9,1.67),.14,"black",BODY,"left")

def interior():
    collection("BUS 05 - Plancher, banquettes, plafond")
    # real stairwell on right front
    box("Main plywood deck",(0,(-2.64+YR)/2,FL-.035),(2.35,-2.64-YR,.07),"floor",BODY)
    box("Forward deck",(-.43,(YF-2.64)/2,FL-.035),(1.49,.86,.07),"floor",BODY)
    for y in (-1.95,-2.35):
        box("Cab to body bracket",(0,y,1.065),(1.95,.08,.065),"steel",BODY)
    for x,z,width in ((1.02,.53,.36),(.78,.82,.33),(.53,1.105,.28)):
        box("Entrance step",(x,-2.21,z),(width,.79,.045),"floor",BODY)
        box("Step aluminium nosing",(x+width/2-.012,-2.21,z+.025),(.024,.79,.02),"alum",BODY)
        for i in range(9):box("Step traction ridge",(x-width/2+.025+i*(width-.05)/8,-2.21,z+.027),(.009,.75,.006),"black",BODY,.001)
    for s in (-1,1):
        for row in range(9):
            y=-3.04-row*.735
            x=s*.711
            # tubular legs and wall fastening; seat front faces forward (+Y)
            for dx in (-.35,.35):
                rod("Seat leg",(x+dx,y+.11,FL),(x+dx,y+.10,FL+.39),.023,"steel",BODY)
                rod("Seat back post",(x+dx,y-.19,FL),(x+dx,y-.24,FL+1.06),.023,"steel",BODY)
                box("Seat foot flange",(x+dx,y+.11,FL+.013),(.11,.12,.026),"steel",BODY)
                for dy in (-.04,.04):bolt((x+dx,y+.11+dy,FL+.03),(0,0,1),BODY)
            box("Bench base",(x,y,FL+.425),(.89,.49,.10),"vinyl",BODY,.045)
            box("Seat back shell",(x,y-.215,FL+.78),(.89,.105,.63),"vinyl",BODY,.045)
            box("Back seam",(x,y-.272,FL+.77),(.80,.009,.52),"seam",BODY,.004)
            box("Under-seat crossbar",(x,y-.12,FL+.19),(.78,.038,.038),"steel",BODY)
        # interior waist liners and roof perforated speaker grilles
        span("Enamel inner side liner",s*1.185,YR,-2.65,FL+.02,1.81,"ivory",BODY,.018)
    for y in (-3.0,-5.7,-8.3):
        for s in (-1,1):
            p=(s*.72,y,2.985)
            box("Cheap speaker housing",p,(.19,.19,.054),"ivory",BODY,.01)
            cyl("Speaker grille",(p[0],p[1],p[2]-.031),.076,.009,"black",BODY,(0,0,1),48)
            for i in range(-5,6):
                for j in range(-5,6):
                    if i*i+j*j<=27:cyl("Perforation",(p[0]+i*.012,p[1]+j*.012,p[2]-.036),.0028,.002,"steel",BODY,(0,0,1),12)
            for dx in (-.078,.078):
                for dy in (-.078,.078):bolt((p[0]+dx,p[1]+dy,p[2]-.03),(0,0,-1),BODY)
    for y in (-3.6,-5.7,-7.8):
        box("Ceiling lamp base",(0,y,3.085),(.14,.31,.035),"ivory",BODY)
        box("Frosted ceiling lamp",(0,y,3.06),(.11,.27,.025),"dome",BODY,.01)
    for x in (-.22,.22):
        box("Aisle edging",(x,-6.18,FL+.007),(.018,7.05,.012),"alum",BODY)
    rod("Entry grab rail",(.93,-2.60,.89),(.93,-2.60,2.05),.023,"alum",BODY)
    rod("Entry grab rail top",(.93,-2.60,2.05),(.65,-2.60,2.05),.023,"alum",BODY)

def doors():
    collection("BUS 06 - Portes et signalisation")
    # front two folding leaves on vertical axes; two leaves turn independently at the outer jambs.
    x=W;top=2.55;bottom=.52
    a,b=YF-.035,YF-.825
    for y in (a,b):
        box("Entry jamb",(x,y,(top+bottom)/2),(.075,.065,top-bottom),"yellow",BODY)
    box("Entry lintel",(x,(a+b)/2,top),(.08,.85,.09),"yellow",BODY)
    for idx,(y,sign) in enumerate(((a,-1),(b,1))):
        leaf=joint("BUS_ENTRY_LEAF_%d"%(idx+1),(x,y,1.55),BODY,"hinge","Z",82)
        mid=y+sign*.184
        for z in (.57,1.15,1.73,2.49):
            box("Door cross rail",(x,mid,z),(.054,.37,.056),"yellow",leaf)
        for yy in (y+sign*.018,y+sign*.354):
            box("Door stile",(x,yy,1.53),(.057,.037,1.95),"yellow",leaf)
        for z,h in ((.86,.52),(1.44,.52),(2.11,.69)):
            box("Door safety glass",(x,mid,z),(.007,.31,h),"glass",leaf,.001)
        for z in (.73,2.33):
            cyl("Door hinge",(x,y,z),.018,.09,"steel",BODY)
            cyl("Door hinge leaf",(x,y+sign*.018,z),.017,.044,"alum",leaf)
        rot(leaf,[(1,0),(181,0),(201,0),(225,-sign*82),(285,-sign*82),(315,0)])
    box("Door drive housing",(1.04,-2.2,2.61),(.24,.70,.12),"ivory",BODY)
    # rear frame with actual opening; not a painted rectangle
    y=YR
    for x in (-.895,.895):
        box("Rear quarter panel",(x,y,(.72+2.8)/2),(.64,.06,2.08),"yellow",BODY,.02)
    box("Rear header",(0,y,2.67),(1.18,.06,.26),"yellow",BODY)
    box("Rear sill",(0,y,.91),(1.18,.08,.38),"yellow",BODY)
    rear=joint("BUS_EMERGENCY_REAR_DOOR",(-.57,y-.045,1.83),BODY,"hinge","Z",-105)
    for x in (-.54,.54):box("Emergency door stile",(x,y-.045,1.84),(.06,.065,1.47),"yellow",rear)
    for z in (1.13,1.78,2.51):box("Emergency door rail",(0,y-.045,z),(1.13,.065,.07),"yellow",rear)
    box("Emergency lower sheet",(0,y-.045,1.45),(1.04,.045,.60),"yellow",rear)
    box("Emergency rear window",(0,y-.048,2.15),(1.04,.008,.66),"glass",rear,.001)
    box("Emergency release",(0.42,y+.005,1.67),(.23,.065,.055),"red",rear)
    for z in (1.28,2.38):cyl("Rear hinge pin",(-.57,y-.065,z),.019,.15,"steel",BODY)
    label("Rear emergency legend","EMERGENCY DOOR",(0,y-.087,1.48),.088,"black",rear)
    rot(rear,[(1,0),(181,0),(225,0),(250,-105),(285,-105),(315,0)])
    # rear bumper and red / amber clusters
    box("Rear bumper",(0,y-.10,.60),(2.46,.23,.20),"black",BODY,.02)
    def lamp(n,p,r,color,axis,parent=BODY):
        a=Vector(axis);v=Vector(p)
        cyl(n+" housing",v,r+.014,.046,"black",parent,axis,48)
        cyl(n+" reflector",v+a*.027,r,.014,"alum",parent,axis,48)
        cyl(n+" lens",v+a*.04,r*.93,.024,color,parent,axis,48)
        for i in range(-5,6):
            # lens ribs are small raised bars in tangent plane
            dx=i*r/6;h=2*math.sqrt(max(0,(r*.87)**2-dx*dx))
            tangent=Vector((1,0,0)) if abs(a.y)>.5 else Vector((0,1,0))
            q=v+a*.053+tangent*dx
            rod("Lens prism",q-Vector((0,0,h/2)),q+Vector((0,0,h/2)),.0022,color,parent,12)
    for s in (-1,1):
        for k,col in enumerate(("amber","warning")):
            lamp("Rear warning",(s*(.72+k*.28),y-.058,2.68),.105,col,(0,-1,0))
            lamp("Front warning",(s*(.72+k*.28),YF+.035,2.68),.105,col,(0,1,0))
        lamp("Tail",(s*.94,y-.055,1.20),.069,"red",(0,-1,0))
        lamp("Turn",(s*.94,y-.055,1.43),.069,"amber",(0,-1,0))
        lamp("Reverse",(s*.94,y-.055,.96),.046,"dome",(0,-1,0))
    label("School bus rear","SCHOOL BUS",(0,y-.05,2.67),.135,"black",BODY)
    # front sign on body header above the truck cab
    label("School bus front","SCHOOL BUS",(0,YF+.035,2.67),.135,"black",BODY,"front")
    # stop arm: parked along left side, extends outboard by 90 degrees.
    p=(-W-.075,-2.12,1.98)
    box("STOP motor casing",(-W-.035,-2.12,1.98),(.075,.16,.25),"black",BODY)
    arm=joint("BUS_STOP_ARM",p,BODY,"hinge","Z",-90)
    cy=p[1]-.34;cz=p[2];r=.24
    rod("Stop arm shaft",p,(p[0],cy,cz),.024,"steel",arm)
    octagon=[(cy+r*math.cos(PI/8+i*PI/4),cz+r*math.sin(PI/8+i*PI/4)) for i in range(8)]
    panel("Stop octagonal metal backing",octagon,.025,"alum",arm,"X",p[0])
    for s in (-1,1):
        face=[(cy+(a-cy)*.95,cz+(b-cz)*.95) for a,b in octagon]
        panel("Stop red face",face,.004,"red",arm,"X",p[0]+s*.016)
        label("STOP legend","STOP",(p[0]+s*.020,cy,cz),.119,"white",arm,"left" if s<0 else "right")
        for z,col in ((cz-.146,"stop_lower"),(cz+.146,"stop_upper")):lamp("Stop flasher",(p[0]+s*.025,cy,z),.043,col,(s,0,0),arm)
    rot(arm,[(1,0),(181,0),(201,0),(225,-90),(285,-90),(315,0)])
    # alternate warning lamps, using independent shared materials by phase for the two lenses
    # global warning red and amber are keyed as a demo pair; actual timing contract stays explicit
    for name,phase in (("warning",0),("amber",8),("stop_upper",0),("stop_lower",8)):
        p=M[name].node_tree.nodes.get("Principled BSDF")
        p.inputs["Emission Color"].default_value=(*M[name].diffuse_color[:3],1)
        e=p.inputs["Emission Strength"]
        for f in [1,181,200,315]:e.default_value=0;e.keyframe_insert(data_path="default_value",frame=f)
        for f in range(201,301,8):
            e.default_value=3 if ((f-201+phase)//8)%2==0 else 0
            e.keyframe_insert(data_path="default_value",frame=f)

def transition():
    collection("BUS 02 - Interfaces et raccord cabine")
    # Remove actual rear cab sheet/glass/trim only. Preserve driver's controls, nose and chassis.
    prefixes=("Rear cab pressing","Rear stiffener","Rear glass","Rear seal")
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(prefixes):bpy.data.objects.remove(o,do_unlink=True)
    # Side shoulders from the narrower truck cab to the full-width body, with walk-through.
    for s in (-1,1):
        panel("Front shoulder",[(s*.88,1.14),(s*W,1.14),(s*W,2.80),(s*.82,2.80),(s*.82,2.22),(s*.88,2.22)],.055,"yellow",BODY,"Y",YF)
        box("Shoulder lower fairing",(s*1.055,YF+.025,1.05),(.34,.14,.16),"yellow",BODY)
    box("Front body brow",(0,YF,2.53),(1.70,.065,.54),"yellow",BODY,.035)
    box("Cab passage step",(0,YF-.025,1.035),(1.57,.23,.12),"floor",BODY)
    for i in range(11):
        y=-2.0-i*.70
        box("Body crossmember",(0,y,1.075),(2.30,.085,.075),"steel",BODY)
        for s in (-1,1):
            box("Body mount",(s*.392,y,1.032),(.14,.13,.045),"steel",BODY)
            bolt((s*.392,y,1.06),(0,0,1),BODY)
    # match body yellow to original painted cab; preserve original material assignments.
    for n in ("fleet","edge"):
        m=bpy.data.materials.get(n)
        if m:
            c=(.80,.43,.018,1);m.diffuse_color=c
            if m.use_nodes:
                p=m.node_tree.nodes.get("Principled BSDF")
                if p:p.inputs["Base Color"].default_value=c

def captures(out):
    s=bpy.context.scene
    s.render.engine="BLENDER_EEVEE_NEXT";s.render.resolution_x=1200;s.render.resolution_y=800
    s.render.resolution_percentage=100;s.render.image_settings.file_format="JPEG";s.render.image_settings.quality=83
    s.render.film_transparent=False
    w=bpy.data.worlds.new("BUS_studio_world");w.use_nodes=True;w.node_tree.nodes["Background"].inputs[0].default_value=(.55,.58,.65,1);w.node_tree.nodes["Background"].inputs[1].default_value=.65;s.world=w
    collection("BUS 99 - Cameras et lumiere QA")
    for p,target,power,size in [((-5,3,7),(0,-4,1.5),2300,6),((5,-4,6),(0,-4,1.5),2600,6),((-3,-12,6),(0,-5,1.5),2300,5),((0,-6,2.95),(0,-6,1.5),95,2)]:
        l=bpy.data.lights.new("Bus QA area","AREA");l.energy=power;l.shape="DISK";l.size=size
        o=place("Bus QA light",l,p);o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    views=[
      ("01_front_closed",1,(-11,7,5.2),(0,-4.4,1.55),43),
      ("02_right_open",225,(9,2,4.2),(0,-4.1,1.55),41),
      ("03_interior",245,(0,-8.95,2.12),(0,-2.5,1.92),19),
      ("04_rear_open",265,(-8,-15,4.1),(0,-5.8,1.6),43),
      ("05_stop_deployed",225,(-3.4,-3.35,2.55),(-1.28,-2.45,1.99),52)]
    # Save recovery project before render. Runner will save final resting pose after captures.
    bpy.context.preferences.filepaths.save_version=0
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(Path(__file__).stem+".blend")),compress=True)
    for name,frame,p,target,lens in views:
        s.frame_set(frame);bpy.context.view_layer.update()
        d=bpy.data.cameras.new("BUS_QA_"+name);d.lens=lens;d.clip_start=.025;d.clip_end=100
        o=place(d.name,d,p);o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler();s.camera=o
        s.render.filepath=str(out/(name+".jpg"));log("Capture",name)
        bpy.ops.render.render(write_still=True)
    s.frame_set(1)
    s.camera=bpy.data.objects.get("BUS_QA_01_front_closed")
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=="VIEW_3D":
                reg=a.spaces.active.region_3d;reg.view_location=(0,-4.3,1.5);reg.view_distance=14
                reg.view_rotation=Vector((-9,8,4)).to_track_quat("Z","Y")
                a.spaces.active.clip_end=200

def build(output_dir):
    global BODY
    log("Loading exact Ford source")
    bpy.ops.wm.open_mainfile(filepath=str(source()),load_ui=False)
    s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
    root=bpy.data.objects.get("FORD_F256")
    if root is None or bpy.data.objects.get("BODY_DATUM") is None:raise RuntimeError("Chassis Ford F256 / BODY_DATUM manquant")
    # Remove original studio only (including gigantic floor); retain all mechanical objects.
    for o in list(s.objects):
        if o.type in {"CAMERA","LIGHT"} or o.name=="Cyc" or any(c.name.startswith("99 ") for c in o.users_collection):
            bpy.data.objects.remove(o,do_unlink=True)
    collection("BUS 01 - Assemblage")
    BODY=joint("BUS_BODY_ROOT",(0,0,0),root,"body")
    for n,c,me,rough in [
        ("yellow",(.80,.43,.018),.16,.32),("black",(.022,.024,.022),.05,.62),
        ("steel",(.08,.09,.10),.70,.48),("zinc",(.48,.49,.46),.80,.35),
        ("alum",(.48,.53,.57),.70,.28),("ivory",(.53,.53,.43),.10,.56),
        ("floor",(.10,.095,.075),0,.82),("vinyl",(.14,.20,.12),0,.63),
        ("seam",(.11,.15,.09),0,.72),("red",(.52,.018,.012),.10,.34),
        ("white",(.85,.86,.80),0,.48),("amber",(.96,.24,.008),.10,.23),
        ("warning",(.72,.009,.005),.10,.22),("dome",(.70,.71,.63),.05,.30)]:
        mat(n,c,me,rough)
    mat("glass",(.48,.68,.72),.05,.13,.16)
    mat("stop_upper",(.72,.009,.005),.10,.22)
    mat("stop_lower",(.72,.009,.005),.10,.22)
    transition();roof()
    for sign in (-1,1):sidewall(sign)
    interior();doors()
    s.frame_end=315
    for f,n in [(201,"Bus: deploy"),(225,"Entry and STOP open"),(250,"Rear exit open"),(315,"Closed")]:s.timeline_markers.new(n,frame=f)
    s.frame_set(1);bpy.context.view_layer.update()
    pivots=[o for o in s.objects if o.name.startswith("BUS_") and o.type=="EMPTY"]
    rig={"source_commit":PIN,"units":"metres","axes":"X right, Y forward, Z up","body_width_m":2*W,"body_length_m":YF-YR,"seat_rows":9,"seats_per_row":4,"status":"first visual prototype; no OASIS runtime validation","pivots":[{"name":o.name,"parent":o.parent.name if o.parent else None,"world_m":list(o.matrix_world.translation),"role":o.get("role"),"axis":o.get("axis"),"travel":o.get("travel")} for o in pivots]}
    (output_dir/"F256-bus-rig.json").write_text(json.dumps(rig,indent=2),encoding="utf-8")
    log("Body joints",len(pivots),"captures next")
    captures(output_dir)
