import sys
out=sys.argv[1];vv=sys.argv[3] if len(sys.argv)>3 else 'ht';s=open('view.py').read()
s=s.replace("'h':((.5,-1.7,1.62),(0,0,1.5),85,700,800)","'h':((.1,-1.5,1.72),(0,0,1.68),190,640,640),'t':((.7,-1.3,2.0),(0,0,1.7),170,640,640)")
sys.argv=['view.py',sys.argv[2] if len(sys.argv)>2 else 'Cassius.blend',out,'24',vv];s=s.replace('sc.render.filepath=',"co.location.z+=float(os.environ.get('DZ',0));sc.render.filepath=");exec(s)
