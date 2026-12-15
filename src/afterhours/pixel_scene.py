"""Animated low-resolution room drawn entirely with pixel primitives."""
import math
import random
import time
import numpy as np
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtWidgets import QWidget

W, H = 320, 180

def weather(scene, prompt):
    words = set(prompt.lower().replace("-", " ").split())
    if words.intersection({"snow", "snowy", "winter", "icy"}):
        return "snow"
    if scene.layers.get("rain", 0) > .05 or scene.layers.get("window", 0) > .1:
        return "rain"
    return "clear"

def draw_scene(scene, prompt, seconds, energy=0., crt=True):
    """Return a native-resolution image. All coordinates are whole pixels."""
    image = QImage(W, H, QImage.Format_RGB32)
    p = QPainter(image)
    def box(x,y,w,h,c):
        if w > 0 and h > 0:
            p.fillRect(int(x),int(y),int(w),int(h),QColor(c))
    rng = random.Random(173)
    night = any(k in prompt.lower() for k in ("night","midnight","evening","coding"))
    kind = weather(scene,prompt)
    fire = scene.layers.get("fire",0) > .1
    # Plaster, paneling and floor.
    box(0,0,W,H,"#49342f")
    box(0,0,W,112,"#61443a")
    for y in range(5,110,12):
        box(0,y,W,1,"#5a3d34")
        for _ in range(11):
            x=rng.randrange(W)
            box(x,y+3,rng.randrange(2,10),1,"#69483b")
    box(0,108,W,5,"#302522")
    box(0,113,W,3,"#865b41")
    for y in range(117,180,13):
        box(0,y,W,1,"#382820")
        for x in range((y*7)%40, W,44):
            box(x,y,1,12,"#3e2b22")
    # Window frame and sky.
    box(15,12,143,94,"#2c2427")
    box(19,15,135,87,"#936449")
    box(23,19,127,78,"#222d42" if night else "#35485c")
    box(23,62,127,35,"#425369" if night else "#64798a")
    box(23,81,127,16,"#34465d" if night else "#526a7b")
    # Moon and distant stars.
    if kind != "rain":
        box(117,25,10,10,"#c0c3b9")
        box(115,27,14,6,"#c0c3b9")
        box(120,26,2,2,"#a9b2b4")
    for _ in range(28):
        x,y=rng.randrange(24,149),rng.randrange(21,62)
        box(x,y,1,1,"#abb6be")
    # Layered city silhouettes with lit windows.
    for x in range(23,150,11):
        height=rng.randrange(12,34)
        top=97-height
        box(x,top,10,height,"#29384b")
        box(x+2,top-2,5,2,"#29384b")
        for yy in range(top+4,95,5):
            for xx in (x+2,x+6):
                if rng.random() < .45:
                    box(xx,yy,1,2,rng.choice(["#c09560","#768394","#9a7958"]))
    # Clip weather particles to the glass.
    p.save()
    p.setClipRect(23,19,127,78)
    frame=int(seconds*12)
    if kind in ("snow","rain"):
        density = 36 if kind == "snow" else int(28+scene.layers.get("rain",0)*90)
        for i in range(density):
            r=random.Random(900+i)
            x0,y0=r.randrange(130),r.randrange(90)
            speed=r.uniform(.6,1.6)
            if kind == "snow":
                x=23+(x0+int(seconds*speed*5)+int(3*math.sin(seconds+i)))%130
                y=19+(y0+int(seconds*speed*9))%90
                box(x,y,2 if i%3==0 else 1,2 if i%3==0 else 1,"#c4d0d3")
            else:
                x=23+(x0-int(seconds*speed*13))%130
                y=19+(y0+int(seconds*speed*40))%90
                box(x,y,1,4,"#8198aa")
                box(x-1,y+3,1,2,"#8198aa")
    p.restore()
    box(84,18,4,81,"#8a5c43")
    box(22,57,129,3,"#8a5c43")
    box(16,99,145,4,"#a47450")
    box(12,103,152,3,"#3b2a25")
    # Curtains.
    for x in range(10,31,4):
        length=20+(30-x)//2
        box(x,15,4,length,"#744838" if x%8 else "#86513d")
    for x in range(144,160,4):
        box(x,15,4,23+(x-144)//2,"#744838" if x%8 else "#86513d")
    box(8,10,155,3,"#302323")
    # Fireplace or bookshelf on the right.
    if fire:
        box(183,53,124,78,"#302523")
        box(186,56,118,70,"#805341")
        for y in range(60,126,8):
            box(187,y,116,1,"#53372d")
            for x in range(188+(y%16),302,15):
                box(x,y,1,7,"#59392e")
        box(204,73,83,49,"#261f22")
        box(209,79,73,42,"#362126")
        # Hearth glow and animated stepped flames.
        box(214,108,62,10,"#623027")
        box(220,114,48,4,"#9b512d")
        for i in range(15):
            x=215+i*4
            height=int(8+5*math.sin(frame*.39+i*1.7)+
                       4*math.sin(frame*.23+i*.8)+min(5,energy*22))
            height=max(3,height)
            box(x,112-height,4,height,"#b45228")
            box(x+1,113-height,2,max(2,height-3),"#ec8b36")
            box(x+1,110-height,1,4,"#e67b30")
            box(x+1,109-height//2,2,height//2+2,"#ffd078")
        box(219,115,20,2,"#512b20")
        box(249,115,20,2,"#512b20")
        for i in range(7):
            y=110-(frame*2+i*9)%27
            x=222+(i*7+frame//3)%48
            box(x,y,1,1,"#ed9c4e")
        box(179,49,132,6,"#9b6949")
        box(176,47,138,3,"#b07b52")
        box(181,126,129,5,"#9b6949")
    else:
        box(191,27,112,92,"#342621")
        box(195,30,104,84,"#704b35")
        for y in (34,62,90):
            for x in range(200,293,7):
                h=rng.randrange(10,22)
                box(x,y+22-h,5,h,rng.choice(["#985a40","#667360","#a17c4e","#6c4a52"]))
            box(194,y+23,106,4,"#9a6947")
    # Mantel clock and small framed picture.
    box(199,33,14,14,"#392926")
    box(201,35,10,10,"#bb9364")
    box(206,37,1,5,"#584337")
    box(206,41,4,1,"#584337")
    # Table, plant and cup.
    box(47,139,101,6,"#9a6441")
    box(51,145,5,23,"#61412f")
    box(139,145,5,23,"#61412f")
    box(58,132,12,7,"#a26346")
    box(63,121,2,12,"#607049")
    box(57,120,7,4,"#647e52")
    box(64,116,6,5,"#789263")
    box(102,130,10,9,"#d6af7d")
    box(112,132,3,4,"#ad865b")
    box(104,130,6,2,"#55372c")
    for i in range(3):
        y=128-(frame//2+i*4)%11
        box(105+i*2+int(math.sin(seconds+i)*2),y,1,2,"#b8a08b")
    # Record player, spinning disc and a reactive indicator.
    box(187,143,115,22,"#302422")
    box(190,140,109,5,"#85573e")
    box(198,146,42,13,"#211e21")
    box(207,147,23,10,"#494044")
    box(211,148,15,8,"#302a30")
    box(216,150,6,4,"#a86c48")
    box(218+(frame//2)%5,150,2,1,"#dbc09a")
    box(281,151,4,3,"#f1aa58" if energy>.045 else "#9c663a")
    if crt:
        for y in range(1,H,3):
            box(0,y,W,1,QColor(0,0,0,22))
    p.end()
    return image

class PixelScene(QWidget):
    def __init__(self, player, settings, parent=None):
        super().__init__(parent)
        self.player = player
        self.settings = settings
        self.setMinimumHeight(330)
        self.start = time.monotonic()

    def paintEvent(self,event):
        scene,prompt,crt = self.settings()
        with self.player.lock:
            wave = self.player.wave.copy()
        energy = float(np.sqrt(np.mean(wave**2)))
        image = draw_scene(scene,prompt,time.monotonic()-self.start,energy,crt)
        p = QPainter(self)
        p.fillRect(self.rect(),QColor("#1c1717"))
        # Nearest-neighbor scaling preserves the original pixel edges.
        scale = min(self.width()/W,self.height()/H)
        w,h = W*scale,H*scale
        p.drawImage(QRectF((self.width()-w)/2,(self.height()-h)/2,w,h),image)
        p.end()
