"""Turns a factory file (STEP) into a GLB with its names and colours: python step2glb.py in.step out.glb [finest mm] [angle]
Needs the reader next to the project: pip install --target ../downloads/step-reader cadquery-ocp"""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'downloads' / 'step-reader'))
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.RWGltf import RWGltf_CafWriter
from OCP.RWMesh import RWMesh_CoordinateSystem
from OCP.TColStd import TColStd_IndexedDataMapOfStringString
from OCP.Message import Message_ProgressRange
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
import time; t=time.time()
def main(a,b,lin=.1,ang=.35):
    doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF')); r=STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True); r.SetLayerMode(True)
    print('read',r.ReadFile(a),end=' '); r.Transfer(doc); tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); L=TDF_LabelSequence(); tool.GetFreeShapes(L); box=Bnd_Box()
    for i in range(1,L.Length()+1): s=tool.GetShape_s(L.Value(i)); BRepMesh_IncrementalMesh(s,lin,False,ang,True); BRepBndLib.Add_s(s,box)
    w=RWGltf_CafWriter(TCollection_AsciiString(b),True); ok=w.Perform(doc,TColStd_IndexedDataMapOfStringString(),Message_ProgressRange())
    print('shapes',L.Length(),'box',[round(x,1) for x in box.Get()],'ok',ok,round(time.time()-t,1),'s')
main(sys.argv[1],sys.argv[2],*[float(x) for x in sys.argv[3:5]])
