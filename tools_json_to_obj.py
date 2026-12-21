#!/usr/bin/env python3
"""Build a textured OBJ scenery draft from PBS2 Map Generator route JSON.

Optional route JSON field terrain_cross_sections: list per route sample, each item
is a list of elevations corresponding to terrain_offsets_m (left to right).
Without it, terrain sides inherit centerline elevation and are flagged as approximate.
"""
import argparse, json, math, os, random, zipfile
from pathlib import Path

TEX = {
    'asphalt':'asphalt.png','grass':'grass.png','bark':'bark.png','leaves':'leaves.png',
    'roof':'roof.png','wall_a':'house_wall_01.png','wall_b':'house_wall_02.png',
    'wall_c':'house_wall_03.png','concrete':'concrete.png','window':'window_glass.png'
}
class Obj:
    def __init__(self): self.v=[]; self.vt=[]; self.faces=[]; self.mat=None
    def vertex(self,p): self.v.append(p); return len(self.v)
    def face(self,ids,mat): self.faces.append((mat,ids))
    def write(self,path,mtl):
        with open(path,'w',encoding='utf-8') as f:
            f.write('# PBS2 Map Generator | OBJ draft | meters | local coordinates\nmtllib '+mtl+'\n')
            for x,y,z in self.v: f.write(f'v {x:.3f} {y:.3f} {z:.3f}\n')
            current=None
            for mat,ids in self.faces:
                if mat!=current: f.write('usemtl '+mat+'\n'); current=mat
                f.write('f '+' '.join(map(str,ids))+'\n')

def dist(a,b):
    R=6371000; p1=math.radians(a[0]); p2=math.radians(b[0]); dp=p2-p1; dl=math.radians(b[1]-a[1]); q=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(q))
def localize(coords):
    lat0=math.radians(coords[0][0]); out=[(0.0,0.0)]
    for i in range(1,len(coords)):
        a,b=coords[i-1],coords[i]; north=math.radians(b[0]-a[0])*6371000; east=math.radians(b[1]-a[1])*6371000*math.cos(lat0)
        x,y=out[-1]; out.append((x+east,y+north))
    return out

def add_box(o,cx,cy,z,w,d,h,mat):
    p=[(cx-w/2,cy-d/2,z),(cx+w/2,cy-d/2,z),(cx+w/2,cy+d/2,z),(cx-w/2,cy+d/2,z),
       (cx-w/2,cy-d/2,z+h),(cx+w/2,cy-d/2,z+h),(cx+w/2,cy+d/2,z+h),(cx-w/2,cy+d/2,z+h)]
    v=[o.vertex(q) for q in p]
    for face in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(0,3,2,1)]: o.face([v[i] for i in face],mat)
def add_roof(o,cx,cy,z,w,d,h,style='gable'):
    if style=='hip':
        a=o.vertex((cx-w/2,cy-d/2,z)); b=o.vertex((cx+w/2,cy-d/2,z)); c=o.vertex((cx+w/2,cy+d/2,z)); e=o.vertex((cx-w/2,cy+d/2,z)); peak=o.vertex((cx,cy,z+h))
        for face in [(a,b,peak),(b,c,peak),(c,e,peak),(e,a,peak)]: o.face(face,'roof')
    else:
        a=o.vertex((cx-w/2,cy-d/2,z)); b=o.vertex((cx+w/2,cy-d/2,z)); c=o.vertex((cx+w/2,cy+d/2,z)); e=o.vertex((cx-w/2,cy+d/2,z)); p1=o.vertex((cx-w/2,cy,z+h)); p2=o.vertex((cx+w/2,cy,z+h))
        for face in [(a,b,p2,p1),(b,c,p2),(c,e,p1,p2),(e,a,p1)]: o.face(face,'roof')
def add_tree(o,x,y,z,kind):
    rng=random.Random(int(abs(x*13+y*7))+kind*997); height=[7.5,10,6.5,12][kind]; radius=[1.6,2.2,2.8,1.3][kind]
    base=o.vertex((x,y,z)); top=o.vertex((x,y,z+height*.48)); sides=7
    ring=[]
    for i in range(sides):
        a=2*math.pi*i/sides; ring.append(o.vertex((x+math.cos(a)*.22,y+math.sin(a)*.22,z+height*.48)))
    for i in range(sides): o.face([base,ring[i],ring[(i+1)%sides]],'bark')
    if kind==0: # rounded layered crown
        for layer,rr in [(0.42,radius*.72),(0.62,radius),(0.82,radius*.65)]:
            c=o.vertex((x,y,z+height*layer)); r=[]
            for i in range(sides):
                a=2*math.pi*i/sides; r.append(o.vertex((x+math.cos(a)*rr,y+math.sin(a)*rr,z+height*layer)))
            for i in range(sides): o.face([c,r[i],r[(i+1)%sides]],'leaves')
    elif kind==1: # palm-like trunk and fronds
        crown=o.vertex((x,y,z+height));
        for i in range(9):
            a=2*math.pi*i/9; mid=o.vertex((x+math.cos(a)*radius*.55,y+math.sin(a)*radius*.55,z+height*.92)); tip=o.vertex((x+math.cos(a)*radius,y+math.sin(a)*radius,z+height*.73)); o.face([top,mid,tip],'leaves')
    else:
        for layer,rr in [(0.52,radius),(0.72,radius*.78),(0.9,radius*.5)]:
            c=o.vertex((x,y,z+height*layer)); r=[]
            for i in range(sides):
                a=2*math.pi*i/sides; r.append(o.vertex((x+math.cos(a)*rr,y+math.sin(a)*rr,z+height*layer)))
            for i in range(sides): o.face([c,r[i],r[(i+1)%sides]],'leaves')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('json'); ap.add_argument('--out',default='PBS2_OBJ_Export'); ap.add_argument('--trees',type=int,default=180); ap.add_argument('--houses',type=int,default=35); args=ap.parse_args()
    data=json.load(open(args.json,encoding='utf-8')); coords=data.get('route_coordinates_lon_lat') or []
    elev=data.get('elevation_samples') or []
    if len(coords)<2 or len(elev)<2: raise SystemExit('JSON incomplet : route_coordinates_lon_lat et elevation_samples sont requis.')
    # Hard cap: 600 km of real route distance.
    route_km=sum(dist((float(p[1]),float(p[0])),(float(coords[i-1][1]),float(coords[i-1][0]))) for i,p in enumerate(coords) if i>0)/1000.0
    if route_km>600.0: raise SystemExit(f'Route refusée : {route_km:.1f} km, limite 600 km.')
    # Match elevation samples to route points by normalized progress.
    ll=[(float(p[1]),float(p[0])) for p in coords]; xy=localize(ll)
    hs=[float(e.get('elevation_m',0)) for e in elev]
    def h_at(t):
        q=t*(len(hs)-1); i=min(int(q),len(hs)-2); f=q-i; return hs[i]*(1-f)+hs[i+1]*f
    out=Path(args.out); (out/'textures').mkdir(parents=True,exist_ok=True)
    obj=Obj(); offsets=[-50,-40,-30,-20,-10,0,10,20,30,40,50]; rows=[]
    cross=data.get('terrain_cross_sections'); cross_offsets=data.get('terrain_offsets_m',offsets)
    for i,(x,y) in enumerate(xy):
        t=i/max(1,len(xy)-1); z=h_at(t); prev=xy[max(0,i-1)]; nxt=xy[min(len(xy)-1,i+1)]; dx=nxt[0]-prev[0]; dy=nxt[1]-prev[1]; L=max(1e-6,math.hypot(dx,dy)); nx=-dy/L; ny=dx/L
        row=[]
        for j,off in enumerate(offsets):
            zz=z
            if cross and i<len(cross) and len(cross[i])>j: zz=float(cross[i][j])
            row.append(obj.vertex((x+nx*off,y+ny*off,zz-0.15)))
        rows.append(row)
    for i in range(len(rows)-1):
        for j in range(len(offsets)-1): obj.face([rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1]],'grass')
    # Road ribbon on the centreline, 7.2m wide.
    left=[]; right=[]
    for i,(x,y) in enumerate(xy):
        prev=xy[max(0,i-1)]; nxt=xy[min(len(xy)-1,i+1)]; dx=nxt[0]-prev[0]; dy=nxt[1]-prev[1]; L=max(1e-6,math.hypot(dx,dy)); nx=-dy/L; ny=dx/L; z=h_at(i/max(1,len(xy)-1))+.04
        left.append(obj.vertex((x+nx*3.6,y+ny*3.6,z))); right.append(obj.vertex((x-nx*3.6,y-ny*3.6,z)))
    for i in range(len(left)-1): obj.face([left[i],right[i],right[i+1],left[i+1]],'asphalt')
    # Scatter varied trees and houses on both sides, with deterministic spacing.
    rng=random.Random(20261221); length=xy[-1][1] if abs(xy[-1][1])>1 else math.hypot(*xy[-1]);
    for n in range(args.trees):
        t=(n+.5)/max(1,args.trees); idx=min(int(t*(len(xy)-1)),len(xy)-1); x,y=xy[idx]; p=xy[max(0,idx-1)]; q=xy[min(len(xy)-1,idx+1)]; dx=q[0]-p[0]; dy=q[1]-p[1]; L=max(1e-6,math.hypot(dx,dy)); nx=-dy/L; ny=dx/L; side=-1 if n%2 else 1; off=rng.uniform(13,47); z=h_at(t); add_tree(obj,x+nx*side*off,y+ny*side*off,z,rng.randrange(4))
    for n in range(args.houses):
        t=(n+1)/(args.houses+1); idx=min(int(t*(len(xy)-1)),len(xy)-1); x,y=xy[idx]; p=xy[max(0,idx-1)]; q=xy[min(len(xy)-1,idx+1)]; dx=q[0]-p[0]; dy=q[1]-p[1]; L=max(1e-6,math.hypot(dx,dy)); nx=-dy/L; ny=dx/L; side=-1 if n%2 else 1; off=rng.uniform(18,45); cx=x+nx*side*off; cy=y+ny*side*off; z=h_at(t); w=rng.uniform(6,11); d=rng.uniform(7,13); hh=rng.uniform(2.8,4.2); style=n%5; wall=['wall_a','wall_b','wall_c','wall_a','wall_b'][style]; add_box(obj,cx,cy,z,w,d,hh,wall); add_roof(obj,cx,cy,z+hh,w+0.6,d+0.6,rng.uniform(1.2,2.1),'hip' if style in (1,3) else 'gable')
    mtl='pbs2_materials.mtl'; obj.write(out/'route_scenery.obj',mtl)
    with open(out/mtl,'w',encoding='utf-8') as f:
        f.write('# Replace PNG files in textures/ with your own compatible textures.\n')
        for mat,tex in [('asphalt','asphalt.png'),('grass','grass.png'),('bark','bark.png'),('leaves','leaves.png'),('roof','roof.png'),('wall_a','house_wall_01.png'),('wall_b','house_wall_02.png'),('wall_c','house_wall_03.png'),('concrete','concrete.png'),('window','window_glass.png')]:
            f.write(f'newmtl {mat}\nKa 0.25 0.25 0.25\nKd 0.8 0.8 0.8\nKs 0.15 0.15 0.15\nNs 24\nd 1.0\nmap_Kd textures/{tex}\n\n')
    (out/'TEXTURES_A_REMPLACER.txt').write_text('Remplace ces textures par tes propres PNG :\n'+'\n'.join(TEX.values())+'\n\nLe modèle OBJ référence ces noms via le fichier MTL.\n',encoding='utf-8')
    approx=not bool(cross)
    report={'route_length_m':round(sum(dist(ll[i-1],ll[i]) for i in range(1,len(ll))),1),'max_route_length_km':600,'terrain_width_m':100,'terrain_margin_each_side_m':50,'tree_instances':args.trees,'house_instances':args.houses,'terrain_lateral_elevation':'APPROXIMATE_CENTERLINE_ONLY' if approx else 'FROM_CROSS_SECTIONS','note':'OBJ scenery draft. Confirm PBS2 import/conversion workflow before claiming in-game compatibility.'}
    (out/'generation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    zpath=out.with_suffix('.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for p in out.rglob('*'):
            if p.is_file(): z.write(p,p.relative_to(out.parent))
    print('Created:',zpath)
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
