#!/usr/bin/env python3
"""Append placed library OBJ assets to an existing route_scenery.obj using scene_edits.json."""
import argparse,json,math
from pathlib import Path

def main():
 ap=argparse.ArgumentParser();ap.add_argument('scene_manifest');ap.add_argument('--library',default='assets/obj_library');ap.add_argument('--base',default='PBS2_OBJ_Export/route_scenery.obj');ap.add_argument('--out',default='PBS2_OBJ_Export/route_scenery_edited.obj');a=ap.parse_args()
 d=json.loads(Path(a.scene_manifest).read_text());base=Path(a.base).read_text();lib=Path(a.library);verts=[];faces=[]
 for ob in d.get('objects',[]):
  p=lib/(ob['asset']+'.obj')
  if not p.exists():raise SystemExit('Asset introuvable: '+str(p))
  vs=[];fs=[];mat='default'
  for line in p.read_text().splitlines():
   q=line.split()
   if not q:continue
   if q[0]=='v':vs.append(tuple(map(float,q[1:4])))
   elif q[0]=='usemtl':mat=q[1]
   elif q[0]=='f':fs.append((mat,[int(x.split('/')[0]) for x in q[1:]]))
  x,y,z=ob.get('position',[0,0,0]);s=float(ob.get('scale',1));ang=math.radians(float(ob.get('rotation_z_deg',0)));c=math.cos(ang);sn=math.sin(ang);start=len(verts)
  for vx,vy,vz in vs:verts.append((x+s*(vx*c-vy*sn),y+s*(vx*sn+vy*c),z+s*vz))
  for m,ids in fs:faces.append((ob.get('textures',{}).get(m,m),[start+i for i in ids]))
 out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
 lines=base.splitlines(); split=next((i for i,line in enumerate(lines) if line.startswith(('usemtl ','f '))),len(lines))
 with out.open('w') as f:
  f.write('\n'.join(lines[:split])+'\n')
  for v in verts:f.write('v %.4f %.4f %.4f\n'%v)
  f.write('\n'.join(lines[split:])+'\n# User placed OBJ assets\n')
  for m,ids in faces:f.write('usemtl '+m+'\nf '+' '.join(map(str,ids))+'\n')
 print('Exported',out,'instances',len(d.get('objects',[])))
if __name__=='__main__':main()
