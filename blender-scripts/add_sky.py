# free signals: https://194-242-56-10.sslip.io/m/gh
# ============================================================================
#  add_sky.py  -  Adiciona um ceu bonito no Blender (para o print).
#
#  Usa o ceu procedural (Sky Texture / Nishita) no World. E o jeito mais
#  confiavel e bonito para screenshots. O skybox ROSA original do jogo
#  (skybox/pink_*.jpg) e melhor montado no app (engine tem cubemap nativo).
#
#  Uso: aba Scripting -> Open -> add_sky.py -> Run Script.
#  PARA VER o ceu: mude o viewport para o modo "Rendered" (4a bolinha no
#  canto superior direito do viewport), ou no "Material Preview" abra o menu
#  ao lado das bolinhas e marque "Scene World".
# ============================================================================
import bpy
from math import radians

scene = bpy.context.scene
world = scene.world
if world is None:
    world = bpy.data.worlds.new("World")
    scene.world = world

world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()

out = nt.nodes.new("ShaderNodeOutputWorld")
bg  = nt.nodes.new("ShaderNodeBackground")
sky = nt.nodes.new("ShaderNodeTexSky")
sky.sky_type = 'NISHITA'
try:
    sky.sun_elevation = radians(30)   # sol a 30 graus acima do horizonte
    sky.sun_rotation  = radians(45)
    sky.altitude      = 200
except Exception:
    pass
bg.inputs['Strength'].default_value = 1.0

nt.links.new(bg.inputs['Color'], sky.outputs['Color'])
nt.links.new(out.inputs['Surface'], bg.outputs['Background'])

# Garante o motor Eevee (rapido) e o sky visivel no render
scene.render.engine = 'BLENDER_EEVEE'

print("Ceu adicionado. Mude o viewport para 'Rendered' para ver.")
