## name: dekaden
## gruppe: 29
## syntax: dekaden(a,b)
## kurz: Anzahl der Dekaden (Zehnerpotenzen) von a bis b: lg(b/a)
## param: a | Anfang des Bereichs (größer als 0) | 0.1
## param: b | Ende des Bereichs (größer als 0) | 1000
## beispiel: dekaden(0.1,1000)
## hinweis: Ist zugleich der Abstand von a und b auf der log. Skala (1 Dekade = 1 Einheit)
Define LibPub dekaden(zza,zzb)=Func
©dekaden(a,b): Dekaden zwischen a und b = lg(b/a)
Local zzmo
zzmo:=setMode(5,2)
If zza<=0 or zzb<=0 Then
Return "Fehler: a und b müssen größer als 0 sein (log. Skala)"
EndIf
Return log(zzb/zza,10)
EndFunc
