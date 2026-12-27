"""The bag is read with and without the header of an applied strategy."""
import pathlib, sys
import bot, reader
F = bot.Faces(pathlib.Path("faces.npz"))
got = [b[2] for b in bot.View(reader.load("fixtures/live_tracking_bag.jpg"), F).bag]
assert got == ["pistol perdamaian", "bintang beruntung", "bintang beruntung", "baterai foton", "pisau lipat"], got
print("bag ok")
