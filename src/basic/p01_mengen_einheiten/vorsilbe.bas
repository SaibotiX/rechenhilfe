## name: vorsilbe
## gruppe: 2
## syntax: vorsilbe(w,von,nach)
## kurz: Rechnet den Wert w von einer Vorsilbe in eine andere um
## param: w | Zahlenwert | 0.005
## param: von | Vorsilbe vorher als Text: T G M k h da d c m μ n p (ohne Vorsilbe: leerer Text) | "m"
## param: nach | Vorsilbe nachher als Text (μ auch als u, ohne Vorsilbe: leerer Text oder 1) | "μ"
## beispiel: vorsilbe(0.005,"m","μ")
## hinweis: Vorsilben in Anführungszeichen. Groß-/Kleinschreibung beachten: m = Milli, M = Mega. Nicht für Flächen und Volumen (dafür umrechnen)
Define LibPub vorsilbe(zzw,zzvon,zznach)=Func
©vorsilbe(w,von,nach): Vorsilben umrechnen (von und nach in Anführungszeichen)
Local zzs,zze,zzex,zzk,zzj,zzt,zzf,zzr
zzs:={"T","G","M","k","h","da","","1","d","c","m","µ","μ","u","n","p"}
zze:={12,9,6,3,2,1,0,0,0-1,0-2,0-3,0-6,0-6,0-6,0-9,0-12}
zzex:={0,0}
For zzk,1,2
If zzk=1 Then
zzt:=zzvon
Else
zzt:=zznach
EndIf
If when(zzt="",1,0,2)=2 Then
Return "Fehler: Vorsilben als Text in Anführungszeichen eingeben"
EndIf
zzf:=0
For zzj,1,dim(zzs)
If zzs[zzj]=zzt Then
zzf:=1
zzex[zzk]:=zze[zzj]
EndIf
EndFor
If zzf=0 Then
Return "Fehler: unbekannte Vorsilbe "&(zzt)&" (erlaubt: T G M k h da d c m μ n p oder leerer Text, μ auch als u)"
EndIf
EndFor
zzr:=zzw*10^(zzex[1]-zzex[2])
If getType(zzr)="NUM" Then
If fPart(zzr)/=0 Then
Return approx(zzr)
EndIf
EndIf
Return zzr
EndFunc
