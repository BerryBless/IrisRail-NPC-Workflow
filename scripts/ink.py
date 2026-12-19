from studio import *
def link(tree,a,b):
    if isinstance(a,bpy.types.NodeSocket):tree.links.new(a,b)
    else:b.default_value=a
def node(t,k,x,y,title=''):
    n=t.nodes.new('ShaderNode'+k);n.location=x,y;n.label=title;return n
def ramp(t,fac,stops,x,y,title):
    n=node(t,'ValToRGB',x,y,title);r=n.color_ramp;r.interpolation='EASE'
    for i,(pos,col) in enumerate(stops):
        e=r.elements[i] if i<2 else r.elements.new(pos);e.position=pos;e.color=(*col,1)
    link(t,fac,n.inputs[0]);return n.outputs[0]
def mix(t,op,fac,a,b,x,y,title=''):
    n=node(t,'MixRGB',x,y,title);n.blend_type=op
    for j,v in enumerate([fac,a,b]):link(t,v,n.inputs[j])
    return n.outputs[0]
def paint(source=None,wire=False):
    m=bpy.data.materials.new('Signal | '+('Topology' if wire else 'Midnight enamel' if source else 'Porcelain'))
    m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    def dot(normal,vec,x,y):
        a=node(t,'VectorMath',x,y);a.operation='DOT_PRODUCT';link(t,normal,a.inputs[0]);link(t,vec,a.inputs[1])
        b=node(t,'Math',x+180,y);b.operation='MULTIPLY_ADD';link(t,a.outputs[1],b.inputs[0]);b.inputs[1].default_value=.5;b.inputs[2].default_value=.5
        return b.outputs[0]
    g=node(t,'NewGeometry',-1540,-50)
    u=dot(g.outputs['Normal'],(-.48,-.69,.54),-1300,0)
    shades=ramp(t,u,[(0,(.245,.228,.35)),(.424,(.47,.429,.57)),(.49,(.81,.795,.92)),(.707,(.935,.93,.98)),(.76,(1,.99,.97)),(1,(1.19,1.102,1.06))],-880,50,'Key | stepped twilight')
    if source:
        tx=node(t,'TexImage',-1530,510,'Paint | colour only');tx.image=next(n.image for n in source.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB')
        hsv=node(t,'HueSaturation',-1180,560);link(t,tx.outputs[0],hsv.inputs['Color']);hsv.inputs['Saturation'].default_value=1.09;hsv.inputs['Value'].default_value=1.12
        col=hsv.outputs[0]
    else:col=(.69,.72,.73,1)
    v=mix(t,'MULTIPLY',1,col,shades,-500,480,'Lambert bands')
    if source:
        f=node(t,'SeparateXYZ',-1180,-315);link(t,g.outputs['Position'],f.inputs[0])
        a=node(t,'Math',-960,-345);a.operation='SUBTRACT';link(t,f.outputs[2],a.inputs[0]);a.inputs[1].default_value=1
        k=ramp(t,a.outputs[0],[(.41,(0,0,0)),(.47,(1,1,1)),(.56,(1,1,1)),(.66,(0,0,0))],-700,-320,'Gentle face light')
        v=mix(t,'MIX',k,v,mix(t,'MIX',.56,v,col,-270,220),-40,470)
    edge=dot(g.outputs['Normal'],g.outputs['Incoming'],-1300,-670)
    glow=ramp(t,edge,[(.5,(.08,.21,.245)),(.535,(.045,.118,.145)),(.603,(.01,.017,.031)),(.65,(0,0,0))],-855,-650,'Glancing light')
    if source:
        spec=dot(g.outputs['Normal'],(-.254,-.91,.325),-1300,-1100)
        shine=ramp(t,spec,[(.908,(0,0,0)),(.953,(.006,.01,.012)),(.968,(.022,.027,.032)),(.997,(.065,.057,.049))],-870,-1080,'Satin glint')
        hair=ramp(t,a.outputs[0],[(.555,(0,0,0)),(.593,(1,1,1)),(.646,(1,1,1)),(.658,(0,0,0))],-480,-975,'Copper crown')
        band=ramp(t,spec,[(.88,(0,0,0)),(.927,(.025,.006,.008)),(.937,(.16,.055,.029)),(.983,(.19,.082,.057))],-480,-1320,'Copper sheen')
        sheen=mix(t,'MIX',hair,shine,band,-140,-785)
        v=mix(t,'ADD',.86,v,sheen,155,715)
    v=mix(t,'ADD',.22,v,glow,270,470)
    if wire:
        w=node(t,'Wireframe',100,120);w.use_pixel_size=True;w.inputs[0].default_value=.57
        v=mix(t,'MIX',w.outputs[0],v,(.006,.035,.059,1),450,450)
    e=node(t,'Emission',690,440);link(t,v,e.inputs[0]);link(t,e.outputs[0],node(t,'OutputMaterial',900,440).inputs[0])
    return m
def sky():
    t=bpy.context.scene.world.node_tree
    p=node(t,'TexCoord',-1040,0);a=node(t,'VectorMath',-820,0);a.operation='DISTANCE';link(t,p.outputs['Window'],a.inputs[0]);a.inputs[1].default_value=(.45,.64,0)
    c=ramp(t,a.outputs[1],[(0,(.21,.39,.395)),(.35,(.071,.159,.2)),(.64,(.013,.027,.058)),(1,(.006,.011,.03))],-600,20,'Gaslight')
    link(t,c,t.nodes.get('Background').inputs[0])
if __name__=='__main__':
    o,r=load('HD');s=setup();sky();src=o.data.materials[0];src.use_fake_user=True
    for i,(tag,mat) in enumerate([('clay',paint()),('wire',paint(None,True)),('ink',paint(src))]):
        o.data.materials[0]=mat
        shot('01_'+tag,17,1.423,.78,900,950)
        shot('01_'+tag+'_body',-17)
    save(D/'01_ink.blend')
