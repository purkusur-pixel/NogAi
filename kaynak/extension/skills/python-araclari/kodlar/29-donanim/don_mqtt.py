"""Akıllı ev cihazlarıyla MQTT mesajlaşır

Kullanım: python kodlar/29-donanim/don_mqtt.py [mesaj]
  mesaj: varsayılan localhost
Kurulum: pip install paho-mqtt
Gerekir: MQTT sunucusu
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import paho.mqtt.client as m
sunucu, konu, mesaj = A(1, "localhost"), A(2, "ev/salon/isik"), A(3, ""); c = m.Client(m.CallbackAPIVersion.VERSION2); c.on_message = lambda c, u, x: print(x.topic, x.payload.decode()); c.connect(sunucu)
if mesaj: c.loop_start(); c.publish(konu, mesaj).wait_for_publish(); c.loop_stop()
else: c.subscribe(konu); c.loop_forever()
