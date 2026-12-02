## name: potenzcheck
## gruppe: 3
## syntax: potenzcheck(t)
## kurz: Term in drei Formen zum Vergleich mit der eigenen Vereinfachung
## param: t | Term, z. B. (a^2*b)^3/(a*b^2) | (a^2*b)^3/(a*b^2)
## beispiel: potenzcheck((a^2*b)^3/(a*b^2))
## hinweis: Stimmt dein Ergebnis mit einer der drei Formen überein, ist es richtig (sonst mit gleich(a,b) prüfen).
Define LibPub potenzcheck(zzt)=Func
©potenzcheck(t): Term ausmultipliziert, faktorisiert, auf einem Nenner
Local zzq,zzf
zzf:=zzt
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
If fPart(zzq)=0 Then
zzf:=factor(zzt)
EndIf
Else
zzf:=factor(zzt)
EndIf
Return ["Ausmultipliziert",expand(zzt);"Faktorisiert",zzf;"Auf einen Nenner",comDenom(zzt)]
EndFunc
