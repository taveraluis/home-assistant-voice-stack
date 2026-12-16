from wyoming_piper.bilingual import choose, english, spanish

for text in ("Hello.", "The bedroom lights are off.", "6:15 AM", "Good morning!", "Done"):
    assert choose(text, english) == english, text
for text in ("Hola.", "Las luces del dormitorio están apagadas.", "Son las 6:15.", "Hecho", "Buenos días"):
    assert choose(text, english) == spanish, text
assert choose("123", spanish) == spanish
assert choose("Hola", "en_US-danny-low") == "en_US-danny-low"
