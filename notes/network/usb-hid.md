# NETWORK/FORENSICS — USB in pcap: tastiera, mouse, storage

Keyword per `./search.sh`: usb, usbpcap, hid, usbhid, tastiera usb, keystroke, usb password, mouse usb, usb capdata, usb storage.

Cattura di traffico USB (Wireshark/USBPcap). Classica "USB password": una tastiera digita qualcosa e tu lo ricostruisci dai report HID.

## Capire cosa c'è
```bash
tshark -r usb.pcapng -Y 'usb' -T fields -e usb.device_address -e usb.descriptor.bInterfaceClass | sort -u
# Class 3 = HID (tastiere/mouse), 8 = Mass Storage
```

## Tastiera HID → tasti digitati
Report di 8 byte: `byte0`=modifier (shift), `byte2..7`=keycode HID.
```bash
tshark -r usb.pcapng -Y 'usbhid.data' -T fields -e usbhid.data > reports.txt
# se vuoto, prova il campo alternativo:
tshark -r usb.pcapng -Y 'usb.capdata' -T fields -e usb.capdata > reports.txt
python3 templates/usb_hid_decode.py reports.txt
```
Lo script mappa i keycode (gestisce shift, backspace, invio) e stampa il testo.

## Mouse HID → disegno
Report mouse: `byte0`=bottoni, `byte1`=dx, `byte2`=dy (signed int8). Accumula gli spostamenti e **plotta** la traccia quando il bottone è premuto: spesso disegna la flag (come la "GPS art", ma con il mouse).
```bash
tshark -r usb.pcapng -Y 'usb.capdata' -T fields -e usb.capdata > mouse.txt
# poi somma dx,dy e plotta i punti con bottone premuto (matplotlib, aspetto equal)
```

## Mass storage
Se è un disco USB, Wireshark → *File > Export Objects* non aiuta; estrai i blocchi SCSI/READ e ricostruisci il filesystem, oppure cerca direttamente stringhe/flag nei `usb.capdata`.

## Al volo
```bash
# flag in chiaro dentro i dati USB
tshark -r usb.pcapng -T fields -e usb.capdata | tr -d '\n' | xxd -r -p | strings | grep -iE 'flag|ccit'
```
