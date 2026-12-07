"""Simulateur d'objets IoT Smart Home.
Usage : python simulator.py {lamp|heater|temperature|motion|door}

Topics (convention) :
  smarthome/<piece>/<equipement>/state   état rapporté (publié par l'objet)
  smarthome/<piece>/<equipement>/cmd     commande reçue
  smarthome/<piece>/<equipement>/event   événement (mouvement, ouverture...)
  smarthome/<piece>/<equipement>/status  online/offline (Last Will)
"""
import json
import os
import random
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

ROOM = os.getenv("ROOM", "salon")
HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASSWORD")
PERIOD = float(os.getenv("PUBLISH_PERIOD", "5"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Device:
    kind = "generic"
    name = "generic"

    def __init__(self):
        self.device_id = f"{self.name}_{ROOM}"
        self.base = f"smarthome/{ROOM}/{self.name}"
        self.value = {}
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self.device_id)
        self.client.username_pw_set(USER, PASSWORD)
        self.client.will_set(f"{self.base}/status", self.msg({"status": "offline"}), retain=True)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    # ---- messages JSON : device_id + ts + type + value ----
    def msg(self, value):
        return json.dumps({"device_id": self.device_id, "room": ROOM, "type": self.kind,
                           "ts": now(), "value": value})

    def publish_state(self):
        self.client.publish(f"{self.base}/state", self.msg(self.value), qos=1, retain=True)

    def publish_event(self, kind, detail=None):
        self.client.publish(f"{self.base}/event", self.msg({"event": kind, **(detail or {})}), qos=1)

    # ---- MQTT ----
    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print(f"[{self.device_id}] connexion refusée : {reason_code}", flush=True)
            return
        print(f"[{self.device_id}] connecté à {HOST}:{PORT}", flush=True)
        client.subscribe(f"{self.base}/cmd", qos=1)
        for topic in self.extra_topics():
            client.subscribe(topic)
        client.publish(f"{self.base}/status", self.msg({"status": "online"}), retain=True)
        self.publish_state()

    def on_message(self, client, userdata, message):
        try:
            payload = json.loads(message.payload.decode())
            if not isinstance(payload, dict):
                raise ValueError("le message doit être un objet JSON")
            if message.topic.endswith("/cmd"):
                self.handle_cmd(payload.get("value", payload))
                self.publish_state()  # renvoie l'état RÉEL après exécution
            else:
                self.handle_other(message.topic, payload)
        except (ValueError, KeyError, TypeError) as err:  # message invalide : on ignore, on ne plante pas
            print(f"[{self.device_id}] message invalide ignoré : {err}", flush=True)
            self.publish_event("error", {"error": str(err)})

    def extra_topics(self):
        return []

    def handle_cmd(self, value):
        pass

    def handle_other(self, topic, payload):
        pass

    def tick(self):
        """Appelé toutes les PERIOD secondes."""
        self.publish_state()

    def run(self):
        self.client.connect_async(HOST, PORT, keepalive=30)
        self.client.loop_start()  # reconnexion automatique si Mosquitto tombe
        while True:
            time.sleep(PERIOD)
            if self.client.is_connected():
                self.tick()


class Lamp(Device):
    kind, name = "light", "lamp"

    def __init__(self):
        super().__init__()
        self.value = {"on": False, "brightness": 100}

    def handle_cmd(self, v):
        if "on" in v:
            self.value["on"] = bool(v["on"])
        if "brightness" in v:
            b = int(v["brightness"])
            if not 0 <= b <= 100:
                raise ValueError("brightness doit être entre 0 et 100")
            self.value["brightness"] = b


class Heater(Device):
    kind, name = "heater", "heater"

    def __init__(self):
        super().__init__()
        self.value = {"on": False, "target": 21}

    def handle_cmd(self, v):
        if "on" in v:
            self.value["on"] = bool(v["on"])
        if "target" in v:
            t = float(v["target"])
            if not 5 <= t <= 30:
                raise ValueError("target doit être entre 5 et 30")
            self.value["target"] = t


class Temperature(Device):
    kind, name = "temperature", "temp"

    def __init__(self):
        super().__init__()
        self.temp = 19.0
        self.heater_on = False
        self.heater_target = 21.0          # consigne reçue du chauffage
        self.value = {"temperature": self.temp, "unit": "C"}

    def extra_topics(self):  # la température réagit au chauffage
        return [f"smarthome/{ROOM}/heater/state"]

    def handle_other(self, topic, payload):
        v = payload.get("value", {})
        self.heater_on = bool(v.get("on", False))
        self.heater_target = float(v.get("target", 21))

    def handle_cmd(self, v):  # utile pour la démo : forcer une température
        if "temperature" in v:
            self.temp = float(v["temperature"])
            self.value = {"temperature": round(self.temp, 1), "unit": "C"}

    def tick(self):
        target = self.heater_target if self.heater_on else 15.0
        self.temp += (target - self.temp) * 0.05 + random.uniform(-0.1, 0.1)
        self.value = {"temperature": round(self.temp, 1), "unit": "C"}
        self.publish_state()


class Motion(Device):
    kind, name = "motion", "motion"

    def __init__(self):
        super().__init__()
        self.value = {"motion": False}
        self.clear_at = 0

    def trigger(self):
        self.value = {"motion": True}
        self.clear_at = time.time() + 10
        self.publish_event("motion_detected")
        self.publish_state()

    def handle_cmd(self, v):  # démo : {"value":{"trigger":true}}
        if v.get("trigger"):
            self.trigger()

    def tick(self):
        if self.value["motion"] and time.time() >= self.clear_at:
            self.value = {"motion": False}
        elif not self.value["motion"] and random.random() < float(os.getenv("MOTION_PROB", "0.05")):
            self.trigger()
            return
        self.publish_state()


class Door(Device):
    kind, name = "door", "door"

    def __init__(self):
        super().__init__()
        self.value = {"open": False}

    def handle_cmd(self, v):  # démo : {"value":{"open":true}}
        if "open" in v:
            new = bool(v["open"])
            if new != self.value["open"]:
                self.value["open"] = new
                self.publish_event("door_opened" if new else "door_closed")


DEVICES = {"lamp": Lamp, "heater": Heater, "temperature": Temperature, "motion": Motion, "door": Door}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in DEVICES:
        sys.exit("Usage : python simulator.py {" + "|".join(DEVICES) + "}")
    DEVICES[sys.argv[1]]().run()
