"""Save the current game screen and print what the reader sees."""
import sys, bot, reader as r, mss
with mss.MSS() as m: im = bot.grab(m)
if im is None: sys.exit("game not in front")
v = bot.View(im, bot.Faces())
print(v.screen, "coins", v.coins, "level", v.level, r.digits(r.glyphs(im, r.COIN_BOX, 26, 44, True)), r.digits(r.glyphs(im, r.LEVEL_BOX, 46, 66)))
im.resize((1280, 800)).save(sys.argv[1], quality=88)
