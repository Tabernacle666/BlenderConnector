"""F256 Type C rev 013: unified ten-bay body, compact driver glazing, continuous rub rails and integrated front fascia.

Visual references:
1990 Ford B700: https://www.purplewave.com/auction/120321A/item/I9674/1990-Ford-B700-Transit_Vehicles-Bus-Kansas
1994 Ford B700 Blue Bird: https://www.purplewave.com/auction/180619/item/DD5668/1994-Ford-B700_Blue_Bird-Transit_Vehicles-Bus-Kansas
Exhaust layout: Grand Rock school bus catalog, FD302 (1987-94 B600/B700).
https://cdn11.bigcommerce.com/s-0105d/product_images/Catalogs/School%20Bus%20Exhaust.pdf#page=120
1993 Ford B700 Blue Bird 65-passenger reference: https://www.purplewave.com/auction/250318/item/EQ1001/1993-Ford-B700-Transit_Vehicles-Bus-Kansas
Rake, sheet clearances and mounting coordinates are modeled estimates, not factory dimensions.
"""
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
    ("front=YF-.86 if s>0 else YF","front=-1.90; lower_front=YF if s<0 else -1.80"),
    ("n=10 if s<0 else 9;","n=10;"),
    ('span("Waist",x,back,front,FL,1.84','span("Waist",x,back,lower_front,FL,1.84'),
    ('((back,lo),(hi,front))','((back,lo),(hi,lower_front))'),
    ('for z in (.88,1.57,1.79,2.73):','for z in (.88,1.57,1.79,2.73):\n        rail_front=YF if z==2.73 else lower_front'),
    ('(center+radius,front))','(center+radius,rail_front))'),
    ('(back+front)/2,z),(.044,front-back,.048)','(back+rail_front)/2,z),(.044,rail_front-back,.048)'),
    ('    # cabin transition leaves the original Ford door and windshield intact','''    # Use the same section ahead of the entrance; the moving door is the only break.
    if s>0:
        for z in (.88,1.57,1.79):
            box("Black rub rail", (x+s*.027,(YF-.90)/2,z),(.044,YF+.90,.055 if z==.88 else .048),"black",BODY)
    # Continue rivet spacing through the revised forward sheet.
    for z in (1.48,1.77,2.70):
        end=YF if s<0 or z==2.70 else -1.80
        i=0
        while front+.06+i*.12<end:
            bolt((x+s*.027,front+.06+i*.12,z),(s,0,0),BODY)
            i+=1'''),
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
    ("-2.12,1.98","-1.05,1.59"),
    ("YF+.035,2.68","-.365,2.625"),
    ("YF+.035,2.67","-.382,2.625"),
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
    ('for row in range(9):','for row in range(10):'),
    ('y=-3.04-row*.735','y=-1.90-(row+.5)*((-1.90-YR)/10)'),
    ('YR,-2.65,FL+.02','YR,-1.90,FL+.02'),
    ('(x,-6.18,FL+.007),(.018,7.05,.012)','(x,-5.835,FL+.007),(.018,7.70,.012)'),
    ('-2.21','-1.35'),
    ('.79,.045','.84,.045'),
    ('(.024,.79,.02)','(.024,.84,.02)'),
    ('(.009,.75,.006)','(.009,.80,.006)')
])
adapt(old["captures"],[
    ('Path(__file__).stem+".blend"', '"013-f256-bus-continuity.blend"'),
    ('(-1.28,-2.45,1.99),52)]','(-1.28,-1.40,1.60),52),\n      ("06_entry_steps",225,(3,-1.35,1.85),(.65,-1.35,1.10),31),\n      ("07_driver_forward",1,(-.48,-1.93,1.99),(-.2,-.55,2.21),22),\n      ("08_cowl",1,(-3,1.4,1.65),(-.98,-.49,1.20),55),\n      ("09_hood_open_cowl",123,(-3,1.4,1.65),(-.98,-.49,1.20),55),\n      ("10_left_profile",1,(-15,-4.5,2.1),(0,-4.5,1.6),45),\n      ("11_exhaust",1,(3,-10,.85),(.2,-8,.5),35),\n      ("12_right_profile",1,(15,-4.5,2.1),(0,-4.5,1.6),45),\n      ("13_front_fascia",1,(-2.9,4,3.1),(0,-.45,2.65),48)]')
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
    box("Coach front header",(0,-.42,2.6125),(2.36,.065,.205),"yellow",body,.012)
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
    # Lower driver wall now shares the uninterrupted sidewall sheet with the passenger compartment.
    span("Driver fixed rear panel",x,-1.90,-1.57,1.84,2.51,"yellow",body,.044)
    for a,b in ((y-.07,y),(-1.57,-1.50)):
        span("Driver window pillar",x,a,b,1.84,2.51,"yellow",body,.055)
    a,b=-1.50,y-.07;mid=(a+b)/2
    for z in (1.86,2.49):box("Driver window track",(x,mid,z),(.055,b-a,.036),"alum",body)
    for v in (a,b,mid):box("Driver window jamb",(x,v,2.175),(.055,.032,.63),"alum",body)
    box("Driver fixed pane",(x+.008,(mid+b)/2,2.175),(.008,b-mid-.042,.59),"glass",body,.001)
    j=joint("BUS_DRIVER_WINDOW",(x+.026,(a+mid)/2,2.175),body,"slide","Y",(b-a)/2-.04)
    box("Driver sliding pane",(x+.026,(a+mid)/2,2.175),(.008,mid-a-.04,.59),"glass",j,.001)
    for v in (a+.02,mid-.02):box("Driver sliding sash",(x+.026,v,2.175),(.032,.026,.62),"alum",j)
    for z in (1.87,2.48):box("Driver moving rail",(x+.026,(a+mid)/2,z),(.032,mid-a-.025,.026),"alum",j)
    slide(j,(0,(b-a)/2-.04,0))
    # Right lower sheet is shared with the passenger side, ending at the door jamb.
    span("Entry rear fixed upper panel",W,-1.90,B,1.84,2.51,"yellow",body,.044)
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

def refinements():
    body=g["BODY"]
    root=bpy.data.objects["FORD_F256"]
    g["collection"]("BUS 02B - Profile and exhaust")
    box,rod,cyl,panel,mesh,place,bolt=(g[k] for k in ("box","rod","cyl","panel","mesh","place","bolt"))
    # Deform the actual windshield meshes, not the entire cab.
    # Positive Y faces forward. Lower glass advances 55 mm and upper glass
    # recedes 115 mm from 011: about 12 degrees rake.
    def rake(p):
        z=p.z
        p.y+=.055-.170*max(0,min(1,(z-1.69)/.83))
        return p
    def deform(o,fn):
        if o.type!="MESH":return
        o.data=o.data.copy()
        mw=o.matrix_world.copy();inv=mw.inverted()
        for v in o.data.vertices:v.co=inv@fn(mw@v.co)
        o.data.update()
    bpy.context.view_layer.update()
    front_names=("Coach windshield","Windshield vertical seal","Windshield horizontal seal","Coach corner pillar")
    for o in list(bpy.context.scene.objects):
        if o.parent==body and o.name.startswith(front_names):deform(o,rake)
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("BUS_WIPER_"):
            # Transform child geometry first in original world space. Move the pivot
            # then restore each child's world matrix to preserve the new geometry.
            kids=list(o.children)
            for c in kids:deform(c,rake)
            mats=[c.matrix_world.copy() for c in kids]
            mw=o.matrix_world.copy();mw.translation=rake(mw.translation)
            o.matrix_world=mw;bpy.context.view_layer.update()
            for c,m in zip(kids,mats):c.matrix_world=m
            o["axis"]="Y"
    # Continuous upper and lower reveals close the offset at the cowl and header.
    # Two independent triangular corner transitions meet at the zero-offset height.
    def sheet(n,v,f):
        o=place(n,mesh(n,v,f,"yellow"),(0,0,0),body)
        m=o.modifiers.new("Sheet gauge","SOLIDIFY");m.thickness=.004
    sheet("Upper windshield reveal",[(-1.20,-.695,2.51),(1.20,-.695,2.51),(1.22,-.58,2.51),(-1.22,-.58,2.51)],[(0,1,2,3)])
    sheet("Lower windshield reveal",[(-1.20,-.525,1.69),(1.20,-.525,1.69),(1.22,-.58,1.69),(-1.22,-.58,1.69)],[(0,1,2,3)])
    for k in (-1,1):
        zmid=1.69+.83*.055/.17
        v=[(k*1.22,-.525,1.69),(k*1.22,-.58,1.69),(k*1.22,-.58,zmid),(k*1.22,-.58,2.51),(k*1.22,-.695,2.51)]
        sheet("Raked windshield corner return",v,[(0,1,2),(2,3,4)])
    # Coach cowl filler behind the moving hood's rear edge (Y=-.413).
    # Front edge lies aft of that edge; lower edge follows the existing fender skirt.
    # Fixed sheet and inboard weather seal are separate; original hood stays untouched.
    for k in (-1,1):
        v=[(k*1.045,-.435,1.31),(k*1.00,-.435,1.57),
           (k*1.22,-.58,1.69),(k*1.22,-.58,.67),
           (k*1.05,-.605,.78),(k*1.065,-.50,1.02)]
        o=place("Formed fixed cowl cheek",mesh("Cowl cheek",v,[(0,1,2,3,4,5)],"yellow"),(0,0,0),body)
        m=o.modifiers.new("Folded steel","SOLIDIFY");m.thickness=.008
        for a,b in zip(v[:-1],v[1:]):rod("Cowl folded edge",a,b,.009,"yellow",body,16)
        rod("Hood cowl seal",(k*.99,-.45,1.57),(k*1.045,-.45,1.31),.012,"black",body)
        rod("Hood cowl seal",(k*1.045,-.45,1.31),(k*1.07,-.52,1.02),.012,"black",body)
    # Tailpipe follows the rail and rises across the rear axle; full suspension sweep remains to be checked.
    # Preserve silencer, delete only the short original outlet.
    for o in list(root.children):
        if re.sub(r"\.\d{3,}$","",o.name) in ("Tailpipe","Exhaust soot"):
            bpy.data.objects.remove(o,do_unlink=True)
    pts=[(.232,-2.229,.489),(.285,-2.65,.47),(.285,-4.8,.47),
         (.285,-5.48,.68),(.285,-5.84,.97),(.285,-7.13,.97),
         (.285,-7.52,.70),(.285,-8.03,.49),(.285,-9.72,.44),(.285,-9.98,.44)]
    # Smooth continuous bent tube, not disconnected overlapping cylinders.
    path=[Vector(p) for p in pts]
    rings=[];v=[];f=[];N=48
    for i,p in enumerate(path):
        tangent=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        u=tangent.orthogonal().normalized() if not rings else rings[-1][0]
        u=(u-tangent*u.dot(tangent)).normalized();w=tangent.cross(u).normalized()
        rings.append((u,w))
        for radius in (.049,.044):
            for j in range(N):
                a=2*math.pi*j/N;v.append(tuple(p+radius*(math.cos(a)*u+math.sin(a)*w)))
    for i in range(len(path)-1):
        for shell in (0,1):
            for j in range(N):
                a=i*2*N+shell*N+j;b=i*2*N+shell*N+(j+1)%N
                face=(a,b,b+2*N,a+2*N);f.append(face if shell==0 else face[::-1])
    for i in (0,len(path)-1):
        for j in range(N):
            a=i*2*N+j;b=i*2*N+(j+1)%N
            f.append((a,b,b+N,a+N))
    place("Coach rear exhaust",mesh("Bent hollow exhaust",v,f,"steel",smooth=True),(0,0,0),body)
    for y,z in ((-2.8,.47),(-4.65,.47),(-5.85,.97),(-7.08,.97),(-8.75,.46),(-9.55,.44)):
        rod("Exhaust rubber hanger",(.285,y,z+.05),(.39,y,1.01),.012,"black",body)
        cyl("Exhaust clamp",(.285,y,z),.055,.028,"alum",body,(0,1,0),48)
    # Extend the upper nose only; front header lamps stay on an integral brow.
    # Add rounded nose with successive transverse roof profiles.
    def profile(i):
        a=math.pi*i/48
        return (g["W"]*math.cos(a),g["EAVE"]+(g["TOP"]-g["EAVE"])*math.sin(a))
    sections=[(-.58,1,0),(-.48,.998,-.012),(-.42,.985,-.042),(-.405,.968,-.085)]
    vv=[];ff=[]
    for y,scale,dz in sections:
        for i in range(49):
            x,z=profile(i);vv.append((x*scale,y,z+dz))
    for j in range(len(sections)-1):
        for i in range(48):
            a=j*49+i;ff.append((a,a+1,a+50,a+49))
    o=place("Rounded projecting roof brow",mesh("Coach brow",vv,ff,"yellow",smooth=True),(0,0,0),body)
    m=o.modifiers.new("Sheet thickness","SOLIDIFY");m.thickness=.003
    outline=[(x*.968,z-.085) for x,z in (profile(i) for i in range(49))]
    panel("Brow front closure",outline,.025,"yellow",body,"Y",-.405)
    sheet("Roof brow lower return",[(-1.18,-.42,2.51),(1.18,-.42,2.51),(1.22,-.58,2.51),(-1.22,-.58,2.51)],[(0,1,2,3)])
    # Tapered sides join the new forward lamp fascia to the long body.
    for k in (-1,1):
        v=[(k*1.22,-.58,2.80),(k*1.18,-.405,2.715),(k*1.20,-.405,2.51),(k*1.22,-.58,2.51)]
        o=place("Brow side return",mesh("Brow side",v,[(0,1,2,3)],"yellow"),(0,0,0),body)
        m=o.modifiers.new("Sheet thickness","SOLIDIFY");m.thickness=.004

def transition013():
    transition()
    refinements()
g["transition"]=transition013
adapt(old["build"],[
    ('"first visual prototype; no OASIS runtime validation"','"013 unified ten-bay body and continuous rub rails; runtime validation pending"'),
    ('"seat_rows":9','"seat_rows":10'),
    ('    log("Body joints",len(pivots),"captures next")','    validate013(s)\n    log("Body joints",len(pivots),"captures next")')
])
def validate013(scene):
    for side in ("L","R"):
        assert sum(o.name.startswith("BUS_WINDOW_"+side+"_") for o in scene.objects)==10
    assert sum(re.sub(r"\.\d{3,}$","",o.name)=="Bench base" for o in scene.objects)==20
    assert not any(o.name=="Driver fixed lower wall" for o in scene.objects)
    # Ensure each left-side upper rail is one continuous part through the cab.
    bpy.context.view_layer.update()
    for z in (1.57,1.79,2.73):
        matches=[]
        for o in scene.objects:
            if not o.name.startswith("Black rub rail"):continue
            corners=[o.matrix_world@Vector(v) for v in o.bound_box]
            if max(v.x for v in corners)<-1.20 and abs(sum(v.z for v in corners)/8-z)<.005:
                matches.append((min(v.y for v in corners),max(v.y for v in corners)))
        assert any(lo<-9.86 and hi>-.59 for lo,hi in matches),(z,matches)
g["validate013"]=validate013

def build(output_dir):
    g["build"](output_dir)
