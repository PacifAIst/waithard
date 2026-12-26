"""Makes the icons of the app from the ones in brand/: python android/icon.py, needs pillow.

The hatch lies in the middle, where no phone cuts anything off. Behind it is the dark of the shack.
"""
import pathlib
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
OUT, FIELD = HERE / "res", (13, 9, 7)
SIZE, ART = 432, 244                                    # pixels of the whole picture at the finest screens, and of our icon in it

art = Image.open(HERE.parent / "brand" / "icon.png").convert("RGBA").resize((ART, ART), Image.LANCZOS)
# its edge becomes the field behind it
soft = Image.new("L", (ART, ART), 0)
ImageDraw.Draw(soft).rounded_rectangle((12, 12, ART - 13, ART - 13), 60, fill=255)
soft = ImageChops.multiply(soft.filter(ImageFilter.GaussianBlur(5)), art.getchannel("A"))
front = Image.new("RGBA", (SIZE, SIZE), (*FIELD, 255))
front.paste(art.convert("RGB"), ((SIZE - ART) // 2,) * 2, soft)
(OUT / "drawable-nodpi").mkdir(exist_ok=True)
front.convert("RGB").save(OUT / "drawable-nodpi" / "icon_front.webp", quality=92, method=6)

# In one colour: the hatch from above, and the hands of its clock left out. For themed icons, and beside the time
PLAIN = """<?xml version="1.0" encoding="utf-8"?>
<!-- Made by icon.py. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="{size}dp" android:height="{size}dp"
    android:viewportWidth="{wide}" android:viewportHeight="{wide}">
    <group android:translateX="{away}" android:translateY="{away}">
        <path android:fillColor="#ffffff" android:fillType="evenOdd" android:pathData="M32,4 L60,32 L32,60 L4,32 Z M28.8,17 L28.8,36.2 L43,36.2 L43,29.8 L35.2,29.8 L35.2,17 Z" />
    </group>
</vector>
"""
(OUT / "drawable" / "icon_plain.xml").write_text(PLAIN.format(size=108, wide=138, away=37))
(OUT / "drawable" / "clock.xml").write_text(PLAIN.format(size=24, wide=64, away=0))
