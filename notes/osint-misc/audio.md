# MISC — Audio: spettrogramma, Morse, DTMF, LSB

Keyword per `./search.sh`: audio, wav, mp3, spettrogramma, spectrogram, sonic visualiser, audacity, morse, dtmf, lsb audio, sstv, secret sound, melody.

File audio (.wav/.mp3/.ogg/flac). La flag può essere: scritta nello **spettrogramma**, in **Morse**, in toni **DTMF**, nei bit meno significativi, o nei metadati.

## Primo giro
```bash
file audio.wav ; exiftool audio.wav ; strings audio.wav | grep -iE 'flag|ccit'
binwalk audio.wav           # file nascosti in coda/dentro
mediainfo audio.wav
```

## Spettrogramma (il più comune: testo "disegnato" nel suono)
- GUI: **Audacity** (traccia → Spectrogram) o **Sonic Visualiser** (Layer → Add Spectrogram). Regola range/finestra finché leggi la scritta.
- CLI:
```bash
sox audio.wav -n spectrogram -o spec.png     # poi apri spec.png
ffmpeg -i audio.wav -lavfi showspectrumpic=s=1600x800 spec.png
```

## Morse
Se senti bip lunghi/corti: trascrivi `.`/`-` e decodifica (CyberChef "From Morse Code"). Automatico: guarda l'inviluppo d'ampiezza (durate dei toni) in Audacity, o uno script che rileva on/off.

## DTMF (toni telefonici)
Coppie di frequenze = tasti del telefono. Decodifica con `multimon-ng -a DTMF -t wav audio.wav` o tool online; mappa le cifre.

## SSTV (immagine nel suono, tipo radio)
Toni che codificano un'immagine → decodifica con **QSSTV** (o RX-SSTV): spesso l'immagine contiene la flag.

## LSB / campioni
Flag nei bit bassi dei campioni PCM:
```python
import wave
w=wave.open("audio.wav"); d=w.readframes(w.getnframes())
bits="".join(str(b&1) for b in d)
print(bytes(int(bits[i:i+8],2) for i in range(0,len(bits)//8*8,8))[:200])
```
Prova anche LSB a canale alternato, o la differenza tra due canali (stereo): `canale_sx - canale_dx`.

## Velocità/reverse
A volte l'audio è invertito o rallentato: in Audacity *Reverse* / cambia tempo e riascolta.
