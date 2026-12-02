## name: logmittel
## gruppe: 29
## syntax: logmittel(a,b)
## kurz: Mitte von a und b auf der log. Skala = geometrisches Mittel √(a·b)
## param: a | erster Wert (größer als 0) | 2
## param: b | zweiter Wert (größer als 0) | 50
## beispiel: logmittel(2,50)
## hinweis: lg(√(a·b)) = (lg(a)+lg(b))/2
Define LibPub logmittel(zza,zzb)=Func
©logmittel(a,b): Mittelpunkt auf der log. Skala = √(a·b)
Local zzmo
zzmo:=setMode(5,2)
If zza<=0 or zzb<=0 Then
Return "Fehler: a und b müssen größer als 0 sein (log. Skala)"
EndIf
Return sqrt(zza*zzb)
EndFunc
