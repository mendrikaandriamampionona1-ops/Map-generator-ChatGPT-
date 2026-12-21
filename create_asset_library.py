#!/usr/bin/env python3
"""Create reusable OBJ assets for a Madagascar-inspired roadside scenery kit."""
from pathlib import Path
import math,zipfile
OUT=Path(__file__).resolve().parent.parent/'assets'/'obj_library'
class Mesh:
 def __init__(self): self.v=[]; self.f=[]
 def vtx(self,p): self.v.append(p); return len(self.v)
 def face(self,ids,mat): self.f.append((mat,ids))
 def box(self,x,y,z,w,d,h,mat):
  p=[(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z),(x-w/2,y-d/2,z+h),(x+w/2,y-d/2,z+h),(x+w/2,y+d/2,z+h),(x-w/2,y+d/2,z+h)]
  q=[self.vtx(a) for a in p]
  for f in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(0,3,2,1)]: self.face([q[i] for i in f],mat)
 def cyl(self,x,y,z,r,h,mat,n=12):
  a=[];b=[]
  for i in range(n):
   t=2*math.pi*i/n;a.append(self.vtx((x+r*math.cos(t),y+r*math.sin(t),z)));b.append(self.vtx((x+r*math.cos(t),y+r*math.sin(t),z+h)))
  for i in range(n): self.face([a[i],a[(i+1)%n],b[(i+1)%n],b[i]],mat)
 def roof(self,x,y,z,w,d,h,mat='roof'):
  a=self.vtx((x-w/2,y-d/2,z));b=self.vtx((x+w/2,y-d/2,z));c=self.vtx((x+w/2,y+d/2,z));e=self.vtx((x-w/2,y+d/2,z));p=self.vtx((x,y,z+h))
  for f in [(a,b,p),(b,c,p),(c,e,p),(e,a,p)]:self.face(f,mat)
 def write(self,name,desc):
  p=OUT/(name+'.obj');p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('w') as f:
   f.write(f'# {desc}\n# Units: meters\nmtllib library.mtl\n')
   for x,y,z in self.v:f.write(f'v {x:.4f} {y:.4f} {z:.4f}\n')
   cur=''
   for mat,ids in self.f:
    if cur!=mat:f.write('usemtl '+mat+'\n');cur=mat
    f.write('f '+' '.join(map(str,ids))+'\n')
  return p
assets=[]
def add(name,desc,fn):
 m=Mesh();fn(m);assets.append((m.write(name,desc),desc))
def house(m):
 m.box(0,0,0,7,8,3.1,'wall_plaster');m.roof(0,0,3.1,7.6,8.6,2.0);m.box(0,-4.06,0.8,1.2,.12,1.7,'door_wood')
 for x in (-2.1,2.1):m.box(x,-4.07,1.25,1.15,.1,1.05,'window_glass')
add('madagascar_house','Maison rurale malgache, murs crépis, toiture inclinée, porte et fenêtres',house)
def market(m):
 m.box(0,0,1.6,4.8,3.2,.18,'wood');m.cyl(-2,-1.2,0,.12,1.6,'wood');m.cyl(2,-1.2,0,.12,1.6,'wood');m.cyl(-2,1.2,0,.12,1.6,'wood');m.cyl(2,1.2,0,.12,1.6,'wood')
 for x in (-2.2,2.2):m.vtx((x,-1.5,1.7));m.vtx((x,1.5,1.7))
 a=m.vtx((-2.5,-1.7,1.7));b=m.vtx((2.5,-1.7,1.7));c=m.vtx((2.5,1.7,1.7));d=m.vtx((-2.5,1.7,1.7));p=m.vtx((0,0,3.0));m.face([a,b,p],'canopy');m.face([b,c,p],'canopy');m.face([c,d,p],'canopy');m.face([d,a,p],'canopy')
add('roadside_market_stall','Petit étal de marché couvert, structure bois et bâche',market)
def shelter(m):
 m.box(0,0,1.1,5,2.2,.18,'concrete');m.box(-2.25,0,0,0.18,2.2,2.5,'concrete');m.box(2.25,0,0,.18,2.2,2.5,'concrete');m.box(0,0,2.55,5.3,2.5,.18,'roof');m.box(0,.92,1.5,3.8,.12,.18,'metal')
add('bus_stop_shelter','Abribus rural avec banc, poteaux et toit',shelter)
def pole(m):
 m.cyl(0,0,0,.13,8,'wood');m.box(0,0,7.8,4,.13,.16,'metal');m.box(-1.4,0,7.55,.12,.12,.5,'metal');m.box(1.4,0,7.55,.12,.12,.5,'metal')
 for x in (-1.5,1.5):m.cyl(x,0,7.25,.07,.5,'insulator',8)
add('utility_pole','Poteau électrique rural avec traverse et isolateurs',pole)
def sign(m):
 m.cyl(0,0,0,.07,2.6,'metal',8);m.box(0,0,2.1,1.4,.10,.65,'sign_face');m.box(0,-.06,2.1,1.25,.02,.52,'sign_white')
add('road_sign','Panneau routier rectangulaire sur poteau',sign)
def fence(m):
 for x in (-2,0,2):m.box(x,0,0,.12,.12,1.2,'wood')
 for z in (.4,.95):m.box(0,0,z,4.2,.10,.10,'wood')
add('wood_fence_4m','Segment de clôture en bois de quatre mètres',fence)
def tree(m):
 m.cyl(0,0,0,.22,5.5,'bark');
 for k in range(8):
  a=k*math.pi/4;start=m.vtx((0,0,5.1));mid=m.vtx((math.cos(a)*1.5,math.sin(a)*1.5,5.7));tip=m.vtx((math.cos(a)*3.0,math.sin(a)*3.0,4.6));m.face([start,mid,tip],'leaves')
add('palm_tree','Palmier tropical avec tronc et huit palmes',tree)
def concrete_pipe(m):
 m.cyl(0,0,0,1.0,2.5,'concrete',20);m.cyl(0,0,.08,.78,2.34,'dark_opening',20)
add('culvert_pipe','Buse de drainage béton, entrée circulaire',concrete_pipe)
def barrier(m):
 m.box(0,0,.45,4,.25,.9,'concrete');m.box(0,-.14,.95,4,.08,.12,'reflector')
add('road_barrier','Barrière béton de bord de route avec bande réfléchissante',barrier)
(OUT/'library.mtl').write_text(''.join(f'newmtl {mat}\nKa 0.2 0.2 0.2\nKd 0.8 0.8 0.8\nKs 0.15 0.15 0.15\nNs 24\nd 1\nmap_Kd textures/{tex}\n\n' for mat,tex in [('wall_plaster','wall_plaster.png'),('roof','roof_tile.png'),('door_wood','wood.png'),('window_glass','glass.png'),('wood','wood.png'),('canopy','market_tarp.png'),('concrete','concrete.png'),('metal','metal.png'),('insulator','ceramic.png'),('sign_face','sign.png'),('sign_white','white.png'),('leaves','tropical_leaves.png'),('bark','bark.png'),('dark_opening','dark.png'),('reflector','reflective.png')]),encoding='utf-8')
(OUT/'TEXTURES_README.txt').write_text('Textures à fournir dans textures/ (PNG) : wall_plaster.png, roof_tile.png, wood.png, glass.png, market_tarp.png, concrete.png, metal.png, ceramic.png, sign.png, white.png, tropical_leaves.png, bark.png, dark.png, reflective.png. Remplacer les fichiers en conservant les noms. Les modèles OBJ sont des bases modifiables, pas des modèles scannés photogrammétriques.',encoding='utf-8')
(OUT/'CATALOGUE.txt').write_text('BIBLIOTHEQUE OBJ REUTILISABLE\n'+'\n'.join(f'{p.name}: {d}' for p,d in assets),encoding='utf-8')
zip_path=OUT.parent/'PBS2_OBJ_Asset_Library.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
 for p in OUT.rglob('*'):
  if p.is_file():z.write(p,p.relative_to(OUT.parent))
print('Created',zip_path,'assets',len(assets))
