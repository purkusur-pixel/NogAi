"""STL'yi tarayıcıda döndürülen 3B sayfa yapar

Kullanım: python kodlar/32-3b-stl/stl_web.py [dosya]
  dosya: varsayılan ornek/kup.stl
Kurulum: pip install trimesh opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import base64, trimesh as t
dosya = A(1, "ornek/kup.stl"); v = base64.b64encode(t.load_mesh(dosya).export(file_type="stl")).decode()
open("cikti/model.html", "w", encoding="utf-8").write('''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>3B model</title><style>body{margin:0;background:#e9edf3}</style><script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"}}</script><script type="module">
import * as T from "three";import{STLLoader}from"three/addons/loaders/STLLoader.js";import{OrbitControls}from"three/addons/controls/OrbitControls.js";
const g=new STLLoader().parse(Uint8Array.from(atob("''' + v + '''"),c=>c.charCodeAt(0)).buffer);g.rotateX(-Math.PI/2);g.center();g.computeVertexNormals();g.computeBoundingSphere();const r=g.boundingSphere.radius,s=new T.Scene(),k=new T.PerspectiveCamera(40,innerWidth/innerHeight,r/100,r*50),o=new T.WebGLRenderer({antialias:true,alpha:true});k.position.set(r*2,r*1.5,r*2.4);
s.add(new T.Mesh(g,new T.MeshStandardMaterial({color:0x1f5fd0,roughness:.5,flatShading:true})),new T.HemisphereLight(0xffffff,0x667788,2));const l=new T.DirectionalLight(0xffffff,2);l.position.set(1,2,1.5);s.add(l);document.body.append(o.domElement);const c=new OrbitControls(k,o.domElement);c.autoRotate=true;
function b(){o.setSize(innerWidth,innerHeight);k.aspect=innerWidth/innerHeight;k.updateProjectionMatrix()}addEventListener("resize",b);b();o.setAnimationLoop(()=>{c.update();o.render(s,k)})</script></html>''')
