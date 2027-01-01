from pathlib import Path
import cadquery as cq
out=Path(__file__).parent/'models'
out.mkdir(exist_ok=True)
def w():return cq.Workplane("XY")
def box(x,y):return w().rect(x,y).extrude(6)
def disc(r):return w().circle(r).extrude(6)
def save(name,obj):
 assert obj.val().isValid(),name
 cq.exporters.export(obj,str(out/(name+'.stl')),tolerance=.015,angularTolerance=.16)
 print(name,flush=True)
save('cube',box(6,6))
save('round_plate',box(21,16).edges('|Z').fillet(2))
save('wedge',box(22,12).edges('>Z and >X').chamfer(4))
save('cone',w().circle(9).workplane(offset=6).circle(3).loft())
save('hex_nut',w().polygon(6,16).extrude(6).cut(disc(4)))
save('washer',disc(10).cut(disc(5)))
save('slot',box(24,14).cut(w().slot2D(19,4).extrude(6)))
save('cross',box(5,20).union(box(20,5)))
save('tee',box(5,20).union(box(20,4).translate((0,8,0))))
save('angle',box(4,18).union(box(18,4).translate((7,-7,0))))
save('web',box(2,20).union(box(16,2).translate((0,9,0))).union(box(16,2).translate((0,-9,0))))
save('clip',disc(10).cut(disc(8)).cut(box(11,2).translate((6,0,0))))
save('star',w().polygon(3,21).extrude(6).union(w().polygon(3,21).extrude(6).rotate((0,0,0),(0,0,1),180)))
save('bracket',box(24,12).faces('>Z').workplane().pushPoints([(-8,0),(8,0)]).hole(4))
save('grid',box(23,23).faces('>Z').workplane().rarray(7,7,3,3).hole(5))
save('ellipse',w().ellipse(12,5).extrude(6))
save('keyhole',box(20,16).cut(disc(4)).cut(box(8,2).translate((4,0,0))))
save('boss',box(20,20).faces('>Z').workplane().circle(5).extrude(5).faces('>Z').workplane().hole(3))
save('countersink',box(15,15).faces('>Z').workplane().cskHole(4,10,90))
save('rib',box(22,12).faces('>Z').workplane().rect(18,1).extrude(8))
for i,v in enumerate([.22,.39,.40,.41,.8]):
 save('shell'+str(i),box(18,14).cut(box(18-2*v,14-2*v)))
for i,v in enumerate([.05,.15,.2,.33,.4]):
 save('fork'+str(i),box(18,8).cut(box(15,v).translate((2,0,0))))
