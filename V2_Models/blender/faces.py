"""The portraits of the new people, after make.py: python V2_Models/blender/faces.py manolo …"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
TOP = HERE.parent.parent
sys.path[:0] = [str(TOP / "blender")]
import faces

if __name__ == "__main__":
    faces.BLENDS, faces.OUT = TOP / "build" / "v2", HERE.parent / "web" / "faces"
    for n in sys.argv[1:] or sorted(p.stem for p in (HERE.parent / "web").glob("*.glb")): faces.portrait(n)
