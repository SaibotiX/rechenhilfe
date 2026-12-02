## name: georeiheunendl
## gruppe: 13
## syntax: georeiheunendl(b1,q,s)
## kurz: Unendliche geometrische Reihe s=b1/(1-q) für |q|<1, x=gesucht
## param: b1 | erstes Glied b1 (nicht 0) | 1
## param: q | Quotient q (konvergent nur für -1 < q < 1) | 1/2
## param: s | Summe s der unendlichen Reihe | x
## beispiel: georeiheunendl(1,1/2,x)
## hinweis: Für |q| ≥ 1 ist die Reihe divergent (keine Summe). Form 1+q+q²+… : b1 = 1 eingeben
Define LibPub georeiheunendl(zzb1,zzq,zzs)=Func
©georeiheunendl(b1,q,s): s=b1/(1-q) für |q|<1 – gesuchte Größe als x
Local zzu,zza,zzb,zzc,zzt,zzw
zzu:=0
If string(zzb1)="x" Then
zzu:=zzu+1
EndIf
If string(zzq)="x" Then
zzu:=zzu+1
EndIf
If string(zzs)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzb1)/="x" Then
zzt:=approx(zzb1)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: b1 darf nicht 0 sein (sonst keine geometrische Folge)"
EndIf
EndIf
EndIf
If string(zzs)/="x" Then
zzt:=approx(zzs)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: s = 0 ist unmöglich (b1 ist nicht 0, also ist auch s nicht 0)"
EndIf
EndIf
EndIf
zza:=zzb1
zzb:=zzq
zzc:=zzs
If string(zzq)="x" Then
zzt:=approx(zzb1)
zzw:=approx(zzs)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" Then
Return "Fehler: wenn q = x ist, müssen b1 und s Zahlen sein"
EndIf
zzb:=1-zzb1/zzs
zzt:=approx(zzb)
If abs(zzt)>=1 Then
Return "Fehler: das ergibt q = "&string(zzt)&", aber für |q| ≥ 1 ist die Reihe divergent (keine Lösung)"
EndIf
If zzt=0 Then
Return "Fehler: das ergibt q = 0 (b1 = s), das ist keine geometrische Reihe"
EndIf
Else
zzt:=approx(zzq)
If getType(zzt)/="NUM" Then
Return "Fehler: q muss eine Zahl sein (Konvergenz |q| < 1 wird geprüft)"
EndIf
If zzt=0 Then
Return "Fehler: q darf nicht 0 sein (sonst keine geometrische Folge)"
EndIf
If abs(zzt)>=1 Then
Return "divergent: |q| ≥ 1, die unendliche Reihe hat keine Summe"
EndIf
If string(zzs)="x" Then
zzc:=zzb1/(1-zzq)
Else
zza:=zzs*(1-zzq)
EndIf
EndIf
Return ["b1",zza;"q",zzb;"s",zzc]
EndFunc
