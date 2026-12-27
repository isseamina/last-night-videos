# Settings for one person. A file called person.json in the working folder overrides these (the defaults are Cassius).
import json,os
W=dict(live=False,name='Cassius',body='Sports_Male_01',bodycode='m021',head='Male_Adult_05',headcode='m009',cut=1.53,sex='m',sculpt=False,dropback=False,
 tunic=dict(hw=.44,top=1.54,len=1.03,neck=.115,arm=.27,gather=.36,stripe='clavi'),belt=1.0,shawl=False,skin=[.66,1.455],scarf=True,buckle=True,pin=True,necktop=1.545,sidez=1.2,beads=False,hairbase='tx/head.jpg',pose=None,cloak=True,neck=True,bulk=None,apron=False,pouch=False,beltmat=None,beltw=1,cloaklen=1,cloakborder=False,cuirass=False,sword=False,bracers=False,torc=False,braids=False,size=1)
if os.path.exists('person.json'):
    for k,v in json.load(open('person.json')).items():W[k]={**W[k],**v} if isinstance(v,dict) and isinstance(W.get(k),dict) else v
