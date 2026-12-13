"""F256 Type C coach front revision. Reuses the pinned 010 chassis and body tooling."""
import runpy
from pathlib import Path
import re, math
import bpy
from mathutils import Vector

VIEWS=[]
FRAME=1
# Load the reviewed prior job without executing its build.
p=Path(__file__).with_name("010-f256-bus.py")
old=runpy.run_path(str(p))
g=old["build"].__globals__
g["YF"]=-.58
W,FL=1.22,1.14
A,B=-.90,-1.80
MID=(A+B)/2

def adapt(fn, edits):
    # Patch only the named function from the immutable 010 revision.
    import inspect, textwrap
    s=textwrap.dedent(inspect.getsource(fn))
    for before,after in edits:
        if before not in s: raise RuntimeError("010 source mismatch: "+before)
        s=s.replace(before,after)
    exec(compile(s,str(p),"exec"),g)
    
adapt(old["sidewall"],[
    ("front=YF-.86 if s>0 else YF","front=-1.80 if s>0 else -2.64"),
    ('span("Skirt",x,a,b,.67,FL,"yellow",BODY,.04)', '''if s>0 and a<-3.86 and b>-3.64:
            span("Skirt",x,a,-3.86,.67,FL,"yellow",BODY,.04)
            span("Skirt",x,-3.64,b,.67,FL,"yellow",BODY,.04)
            span("Fuel filler lower surround",x,-3.86,-3.64,.67,.87,"yellow",BODY,.04)
            span("Fuel filler upper surround",x,-3.86,-3.64,1.07,FL,"yellow",BODY,.04)
        else:span("Skirt",x,a,b,.67,FL,"yellow",BODY,.04)'''),
    ('if b>a:box("Black rub rail",(x+s*.027,(a+b)/2,z),(.044,b-a,.055),"black",BODY)', '''for u,v in ([(a,-3.86),(-3.64,b)] if s>0 and a<-3.86 and b>-3.64 else [(a,b)]):
                    if v>u:box("Black rub rail",(x+s*.027,(u+v)/2,z),(.044,v-u,.055),"black",BODY)''')
])
adapt(old["doors"],[
    ("a,b=YF-.035,YF-.825","a,b=-.935,-1.765"),
    ("mid=y+sign*.184","mid=y+sign*.201"),
    ("(.054,.37,.056)","(.054,.402,.056)"),
    ("y+sign*.354","y+sign*.384"),
    ("(.007,.31,h)","(.007,.342,h)"),
    ("(1.04,-2.2,2.61)","(1.04,-1.35,2.61)")
])
adapt(old["interior"],[
    ('(0,(-2.64+YR)/2,FL-.035),(2.35,-2.64-YR,.07)','(0,(-1.80+YR)/2,FL-.035),(2.35,-1.80-YR,.07)'),
    ('box("Forward deck",(-.43,(YF-2.64)/2,FL-.035),(1.49,.86,.07),"floor",BODY)','box("Driver platform",(-.43,-1.13,.905),(1.50,1.34,.07),"floor",BODY)'),
    ('((1.02,.53,.36),(.78,.82,.33),(.53,1.105,.28))','((1.075,.53,.27),(.805,.815,.27),(.535,1.115,.27))'),
    ('-2.21','-1.35'),
    ('.79,.045','.84,.045'),
    ('(.024,.79,.02)','(.024,.84,.02)'),
    ('(.009,.75,.006)','(.009,.80,.006)')
])
adapt(old["captures"],[
    ('Path(__file__).stem+".blend"', '"011-f256-bus-frontfix.blend"'),
    ('(-1.28,-2.45,1.99),52)]','(-1.28,-2.45,1.99),52),\n      ("06_entry_steps",225,(3,-1.35,1.85),(.65,-1.35,1.10),31),\n      ("07_driver_forward",1,(-.48,-1.93,1.99),(-.2,-.55,2.21),22)]')
])

def transition():
    g["collection"]("BUS 02 - Integral coach front")
    body=g["BODY"]
    box,rod,cyl,span,panel,joint,bolt,slide=(g[k] for k in ("box","rod","cyl","span","panel","joint","bolt","slide"))
    root=bpy.data.objects["FORD_F256"]
    def name(o):return re.sub(r"\.\d{3,}$","",o.name)
    def center(o):
        return sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector((0,0,0)))/8 if o.type=="MESH" else o.matrix_world.translation.copy()
    def discard(o):
        for child in list(o.children):discard(child)
        bpy.data.objects.remove(o,do_unlink=True)
    # Preserve both detailed mirrors, now attached to fixed coach sides.
    for k,s in (("L",-1),("R",1)):
        o=bpy.data.objects.get("MIRROR_"+k)
        if o:
            mw=o.matrix_world.copy()
            o.parent=body
            o.matrix_world=mw
            o.location.x+=s*.22
            for z in (1.54,2.115):
                rod("Fixed coach mirror stay",(s*1.22,-.73,z),(s*1.49,-.595,z),.014,"alum",body)
                box("Mirror mounting plate",(s*1.225,-.73,z),(.025,.12,.09),"steel",body)
    for n in ("DOOR_BASE_L","DOOR_BASE_R","WIPER_L","WIPER_R","VISOR_L","VISOR_R","DIESEL_TANK","SEAT_L","SEAT_R"):
        o=bpy.data.objects.get(n)
        if o:discard(o)
    roof_modules=[o for o in bpy.context.scene.objects if o.name.startswith(("ROOF_LAMP_","ROOF_AUX_","BUS_CORNER_"))]
    for o in roof_modules:discard(o)
    fixed=("Rear cab pressing","Rear stiffener","Rear glass","Rear seal","Backlight header","Pressed compound crown","Headlining","Rain gutter","Front header","B pillar","B pillar foot","B pillar trim","Rocker","Threshold","Step outrigger","Step bracket","Step bolt","Step tray","Extruded grip","Tread bolts","Fixed pillar keeper","Laminated windshield","Windshield gasket","A pillar","A pillar trim","Floor pan","Rubber mat","Floor runner","Seat pedestal","Track","Seat nut","Bench cushion","Bench back","Vinyl pleat","Back pleat","Seat bolster","Back bolster","Piping","Back piping","Retractor","Buckle","Release","Seat belt strap","D loop","Anchor","Dome","Diffuser","Mirror stem","Rear view","Mirror","Feed","Battery lead")
    for o in list(bpy.context.scene.objects):
        if o.parent==root and any(name(o)==n or name(o).startswith(n+".") for n in fixed):
            bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.parent!=root:continue
        n=name(o);q=center(o)
        if n in ("Battery crate","Battery","Latch","Terminal","Battery lid","Anti-slip bead") and q.x>.45 and -2.5<q.y<-1.7:
            o.location+=Vector((-1.486,-1.05,0))
        if n.startswith(("Air reservoir","Air band","Tank stay","Air valve pipe")) and q.x>.45 and -1.9<q.y<-.65:
            o.location.y-=1.48
        if n.startswith(("Cab saddle","Cab insulator","Cab mount")) and q.x>.45 and -1.78<q.y<-1.48:
            o.location.y-=.37
    # Right side tank between axles, behind entrance; exact station is an authored choice.
    fuel=joint("DIESEL_TANK",(.708,-3.78,.637),root,"module")
    box("Coach diesel reservoir",(.708,-3.78,.637),(.535,.924,.510),"steel",fuel,.055)
    for y in (-4.065,-3.495):
        for x in (.435,.981):rod("Tank strap",(x,y,.39),(x,y,.88),.014,"alum",fuel)
        for z in (.39,.88):rod("Tank strap",(.435,y,z),(.981,y,z),.014,"alum",fuel)
        box("Fuel cradle",(.61,y,.355),(.41,.055,.05),"steel",fuel)
        box("Fuel cradle hanger",(.449,y,.64),(.045,.06,.53),"steel",fuel)
    rod("Filler neck",(.84,-3.75,.87),(1.19,-3.75,.97),.043,"steel",fuel,48)
    box("Fuel recess",(1.185,-3.75,.97),(.025,.22,.20),"black",fuel)
    cap=joint("DIESEL_CAP",(1.233,-3.75,.97),fuel,"screw_cap","X",.04)
    cyl("Filler cap",(1.233,-3.75,.97),.055,.027,"zinc",cap,(1,0,0),64)
    for i in range(24):
        a=2*math.pi*i/24
        cyl("Cap knurl",(1.233,-3.75+.052*math.cos(a),.97+.052*math.sin(a)),.0035,.026,"zinc",cap,(1,0,0),12)
    def line(n,pts,r,m):
        for a,b in zip(pts,pts[1:]):rod(n,a,b,r,m,root)
    line("Fuel feed",[(.51,-3.78,.72),(.39,-3.78,.82),(.32,-3.6,.82),(.32,-.57,.82),(.306,-.245,1.01)],.007,"black")
    line("Battery feed",[(-.59,-3.27,.849),(-.42,-3.16,.836),(-.35,-3.16,.826),(-.26,-.244,1.07)],.010,"red")
    y=-.58
    box("Coach front header",(0,y,2.655),(2.44,.065,.29),"yellow",body,.022)
    panel("Coach front apron",[(-W,1.14),(-.94,1.14),(-.94,1.65),(.94,1.65),(.94,1.14),(W,1.14),(W,1.69),(-W,1.69)],.055,"yellow",body,"Y",y)
    for s in (-1,1):
        lo,hi=sorted((s*.045,s*(W-.065)))
        box("Coach windshield",((lo+hi)/2,y-.003,2.10),(hi-lo-.044,.009,.778),"glass",body,.002)
        for x in (lo,hi):box("Windshield vertical seal",(x,y,2.10),(.036,.036,.83),"black",body)
        for z in (1.696,2.504):box("Windshield horizontal seal",((lo+hi)/2,y,z),(hi-lo,.036,.033),"black",body)
        box("Coach corner pillar",(s*(W-.031),y,2.11),(.062,.075,.85),"yellow",body)
        w=joint("BUS_WIPER_"+("L" if s<0 else "R"),(s*.68,y+.038,1.69),body,"hinge","Y",65)
        cyl("Wiper pivot",(s*.68,y+.039,1.69),.024,.038,"black",w,(0,1,0))
        rod("Wiper arm",(s*.68,y+.056,1.70),(s*.42,y+.055,1.91),.010,"black",w)
        rod("Wiper blade",(s*.15,y+.058,1.80),(s*.74,y+.058,2.02),.009,"black",w)
    box("Coach windshield mullion",(0,y,2.10),(.065,.07,.85),"yellow",body)
    # Driver side closed sheet and a two-pane sliding window, no truck door.
    x=-W
    span("Driver fixed lower wall",x,-2.64,y,.67,1.84,"yellow",body,.044)
    span("Driver fixed rear panel",x,-2.64,-1.97,1.84,2.51,"yellow",body,.044)
    for a,b in ((y-.07,y),(-1.97,-1.90)):
        span("Driver window pillar",x,a,b,1.84,2.51,"yellow",body,.055)
    a,b=-1.90,y-.07;mid=(a+b)/2
    for z in (1.86,2.49):box("Driver window track",(x,mid,z),(.055,b-a,.036),"alum",body)
    for v in (a,b,mid):box("Driver window jamb",(x,v,2.175),(.055,.032,.63),"alum",body)
    box("Driver fixed pane",(x+.008,(mid+b)/2,2.175),(.008,b-mid-.042,.59),"glass",body,.001)
    j=joint("BUS_DRIVER_WINDOW",(x+.026,(a+mid)/2,2.175),body,"slide","Y",(b-a)/2-.04)
    box("Driver sliding pane",(x+.026,(a+mid)/2,2.175),(.008,mid-a-.04,.59),"glass",j,.001)
    for v in (a+.02,mid-.02):box("Driver sliding sash",(x+.026,v,2.175),(.032,.026,.62),"alum",j)
    for z in (1.87,2.48):box("Driver moving rail",(x+.026,(a+mid)/2,z),(.032,mid-a-.025,.026),"alum",j)
    slide(j,(0,(b-a)/2-.04,0))
    span("Entry front fixed panel",W,A,y,.67,1.84,"yellow",body,.045)
    box("Entry quarter glass",(W-.009,(A+y)/2,2.17),(.008,y-A-.07,.59),"glass",body,.001)
    for v in (y-.025,A+.025):span("Entry quarter pillar",W,v-.025,v+.025,1.84,2.51,"yellow",body,.06)
    for z in (1.86,2.49):box("Entry quarter rail",(W,(A+y)/2,z),(.05,y-A,.04),"alum",body)
    box("Upper landing",(.245,MID,FL-.035),(.23,.85,.07),"floor",body)
    for x,z0,z1 in ((.94,.53,.84),(.67,.84,FL)):
        box("Step riser",(x,MID,(z0+z1)/2),(.025,.84,z1-z0),"steel",body)
    for v in (A+.025,B-.025):
        panel("Stepwell closure",[(.36,FL),(.36,.49),(1.22,.49),(1.22,.555),(.94,.555),(.94,.84),(.67,.84),(.67,FL)],.035,"steel",body,"Y",v)
    rod("Entry handrail",(1.12,B-.02,.75),(.63,B-.02,2.05),.023,"alum",body)
    # Independent driver's seat instead of a truck bench across the entrance.
    for x in (-.76,-.24):
        box("Driver seat rail",(x,-1.33,1.045),(.075,.52,.045),"alum",body)
        for v in (-1.11,-1.55):box("Seat mount",(x,v,.98),(.12,.11,.09),"steel",body)
    seat=joint("BUS_DRIVER_SEAT",(-.50,-1.33,1.26),body,"slide","Y",.18)
    box("Driver suspension",(-.50,-1.33,1.13),(.49,.42,.15),"black",seat,.035)
    box("Driver cushion",(-.50,-1.33,1.26),(.59,.52,.15),"vinyl",seat,.06)
    box("Driver back",(-.50,-1.57,1.56),(.59,.12,.57),"vinyl",seat,.05)
    box("Driver buckle",(-.17,-1.39,1.30),(.055,.08,.13),"black",seat)
    for i in range(11):
        v=-2.0-i*.70
        box("Body crossmember",(0,v,1.075),(2.30,.085,.075),"steel",body)
        for s in (-1,1):
            box("Body mount",(s*.392,v,1.032),(.14,.13,.045),"steel",body)
            bolt((s*.392,v,1.06),(0,0,1),body)
    for n in ("fleet","edge"):
        m=bpy.data.materials.get(n)
        if m:
            c=(.80,.43,.018,1);m.diffuse_color=c
            if m.use_nodes:
                q=m.node_tree.nodes.get("Principled BSDF")
                if q:q.inputs["Base Color"].default_value=c
    for n in ("DOOR_BASE_L","DOOR_BASE_R","Pressed compound crown","Headlining","Bench cushion"):
        assert bpy.data.objects.get(n) is None,n
    assert bpy.data.objects.get("TILT_FRONT") is not None

g["transition"]=transition
adapt(old["build"],[('"first visual prototype; no OASIS runtime validation"','"011 integral coach front; OASIS runtime validation pending"')])
def build(output_dir):
    g["build"](output_dir)
