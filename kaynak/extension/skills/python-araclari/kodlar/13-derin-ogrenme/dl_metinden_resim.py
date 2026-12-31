"""Yazıdan resim üretir (Stable Diffusion)

Kullanım: python kodlar/13-derin-ogrenme/dl_metinden_resim.py [istem]
  istem: varsayılan a watercolor painting of Istanbul
Kurulum: pip install diffusers torch transformers
Gerekir: güçlü ekran kartı, model indirme
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import torch
from diffusers import AutoPipelineForText2Image
istem = A(1, "a watercolor painting of Istanbul"); AutoPipelineForText2Image.from_pretrained("stabilityai/sd-turbo", torch_dtype=torch.float16).to("cuda")(istem, num_inference_steps=2, guidance_scale=0).images[0].save("cikti/uretilen.png")
