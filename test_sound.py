import winsound

# Plays the sound once synchronously
winsound.PlaySound("alarm.wav", winsound.SND_FILENAME)
print("Finished playing alarm!")