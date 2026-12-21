#!/usr/bin/env python3
"""Edit a PBS2 OBJ scene manifest: add/move/rotate/scale/delete objects and assign textures."""
import argparse,json
from pathlib import Path

DEFAULT={'schema':'pbs2-scene-edit-v1','objects':[]}
def load(p): return json.loads(Path(p).read_text(encoding='utf-8')) if Path(p).exists() else dict(DEFAULT)
def save(p,d): Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
def main():
 ap=argparse.ArgumentParser(description='PBS2 scene object editor')
 ap.add_argument('manifest',help='scene_edits.json')
 sub=ap.add_subparsers(dest='cmd',required=True)
 a=sub.add_parser('add'); a.add_argument('id'); a.add_argument('asset'); a.add_argument('--x',type=float,default=0); a.add_argument('--y',type=float,default=0); a.add_argument('--z',type=float,default=0)
 m=sub.add_parser('move'); m.add_argument('id'); m.add_argument('--x',type=float); m.add_argument('--y',type=float); m.add_argument('--z',type=float)
 r=sub.add_parser('rotate'); r.add_argument('id'); r.add_argument('--z',type=float,required=True,help='rotation autour de Z en degrés')
 sc=sub.add_parser('scale'); sc.add_argument('id'); sc.add_argument('value',type=float)
 de=sub.add_parser('delete'); de.add_argument('id')
 t=sub.add_parser('texture'); t.add_argument('id'); t.add_argument('material'); t.add_argument('png')
 args=ap.parse_args(); d=load(args.manifest); objs=d.setdefault('objects',[]); found=next((o for o in objs if o['id']==args.id),None)
 if args.cmd=='add':
  if found: ap.error('ID déjà utilisé')
  objs.append({'id':args.id,'asset':args.asset,'position':[args.x,args.y,args.z],'rotation_z_deg':0,'scale':1.0,'textures':{}})
 elif not found: ap.error('Objet introuvable : '+args.id)
 elif args.cmd=='move':
  for i,k in enumerate(('x','y','z')):
   if getattr(args,k) is not None: found['position'][i]=getattr(args,k)
 elif args.cmd=='rotate': found['rotation_z_deg']=args.z
 elif args.cmd=='scale':
  if args.value<=0: ap.error('Échelle doit être > 0')
  found['scale']=args.value
 elif args.cmd=='delete': objs.remove(found)
 elif args.cmd=='texture': found.setdefault('textures',{})[args.material]=args.png
 save(args.manifest,d); print(json.dumps(d,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
