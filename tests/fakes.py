"""Stand-ins for the Pico's hardware and network modules."""
import sys


class Pin:
    IN = OUT = PULL_UP = 1
    IRQ_FALLING = 2
    IRQ_RISING = 4
    all = {}

    def __init__(self, number, mode=0, pull=0, value=1):
        self.level = value
        self.handler = None
        Pin.all[number] = self

    def value(self, level=None):
        if level is None:
            return self.level
        self.level = level

    def irq(self, handler, trigger):
        self.handler = handler

    def edge(self, level):
        self.level = level
        self.handler(self)


class PWM:
    duty = 0

    def __init__(self, pin):
        pass

    def freq(self, hz):
        pass

    def duty_u16(self, value):
        assert 0 <= value <= 65535
        PWM.duty = value


class SPI:
    sent = 0

    def __init__(self, *args, **kwargs):
        pass

    def write(self, data):
        SPI.sent += len(data)


class WLAN:
    PM_NONE = 0
    connected = False
    attempts = 0

    def __init__(self, kind):
        pass

    def active(self, on):
        pass

    def status(self, what):
        assert what == "rssi" and WLAN.connected
        return -50

    def isconnected(self):
        return WLAN.connected

    def connect(self, name, password):
        WLAN.attempts += 1

    def config(self, pm):
        pass


class Response:
    def __init__(self, status, data):
        self.status_code = status
        self.data = data

    def json(self):
        return self.data

    def close(self):
        pass


class Web:
    status = 200
    data = None
    calls = 0
    url = None

    def get(url, timeout=None):
        Web.calls += 1
        Web.url = url
        if Web.data is None:
            raise OSError("no route")
        return Response(Web.status, Web.data)


class Ntp:
    timeout = 1
    fail = False

    def settime():
        if Ntp.fail:
            raise OSError("timed out")


class Machine:
    pass


class Network:
    STA_IF = 0


Machine.Pin, Machine.PWM, Machine.SPI = Pin, PWM, SPI
Network.WLAN = WLAN
sys.modules["machine"] = Machine
sys.modules["network"] = Network
sys.modules["requests"] = Web
sys.modules["ntptime"] = Ntp
