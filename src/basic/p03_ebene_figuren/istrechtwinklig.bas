## name: istrechtwinklig
## gruppe: 6
## syntax: istrechtwinklig(a,b,c)
## kurz: Prüft mit dem Satz des Pythagoras, ob ein Dreieck rechtwinkelig ist
## param: a | Seite a | 8
## param: b | Seite b | 15
## param: c | Seite c | 17
## beispiel: istrechtwinklig(8,15,17)
## hinweis: Die längste Seite wird als Hypotenuse geprüft (Reihenfolge der Seiten egal)
Define LibPub istrechtwinklig(zza,zzb,zzc)=Func
©istrechtwinklig(a,b,c): Ist das Dreieck rechtwinkelig? (Pythagoras-Probe)
Local zzmo,zzva,zzvb,zzvc,zzh,zzp,zzq,zzeh,zzep,zzeq,zzsh,zzsg,zzse,zzsn,zzt,zzd,zzw
zzmo:=setMode(2,2)
If string(zza)="x" or string(zzb)="x" or string(zzc)="x" Then
Return "Fehler: a, b und c müssen Zahlen sein (kein x möglich; Seite berechnen: rechtwdreieck)"
EndIf
zzva:=approx(zza)
zzvb:=approx(zzb)
zzvc:=approx(zzc)
If zzva<=0 or zzvb<=0 or zzvc<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
zzh:=zzvc
zzp:=zzva
zzq:=zzvb
zzeh:=zzc
zzep:=zza
zzeq:=zzb
zzsh:="c"
zzsg:="γ"
zzse:="a²+b²=c²"
zzsn:="a²+b²≠c²"
If zzva>zzh Then
zzh:=zzva
zzp:=zzvb
zzq:=zzvc
zzeh:=zza
zzep:=zzb
zzeq:=zzc
zzsh:="a"
zzsg:="α"
zzse:="b²+c²=a²"
zzsn:="b²+c²≠a²"
EndIf
If zzvb>zzh Then
zzh:=zzvb
zzp:=zzva
zzq:=zzvc
zzeh:=zzb
zzep:=zza
zzeq:=zzc
zzsh:="b"
zzsg:="β"
zzse:="a²+c²=b²"
zzsn:="a²+c²≠b²"
EndIf
If zzp>zzq Then
zzt:=zzp
zzp:=zzq
zzq:=zzt
zzt:=zzep
zzep:=zzeq
zzeq:=zzt
EndIf
If zzh>zzp+zzq Then
Return "Fehler: kein Dreieck möglich (die längste Seite ist länger als die beiden anderen zusammen)"
EndIf
If zzh=zzp+zzq Then
Return "Fehler: Dreieck ist entartet (die längste Seite ist genau so lang wie die beiden anderen zusammen, Fläche 0)"
EndIf
zzt:=approx(zzep^2-(zzeh-zzeq)*(zzeh+zzeq))
zzd:=zzt/(2*zzp*zzq)
If abs(zzd)<=10^(0-12) Then
Return "Ja: rechtwinkelig, Hypotenuse "&(zzsh)&" ("&(zzse)&")"
EndIf
zzw:=arccos(max(min(zzd,1),0-1))
If abs(zzw-90)<0.00005 Then
Return "Nein: nur fast rechtwinkelig, größter Winkel "&(zzsg)&" weicht um weniger als 0.0001° von 90° ab ("&(zzsn)&")"
EndIf
If abs(zzw-90)<0.5 Then
Return "Nein: nur fast rechtwinkelig, größter Winkel "&(zzsg)&" = "&string(round(zzw,4))&"° (gerundete Seiten?)"
EndIf
Return "Nein: nicht rechtwinkelig, größter Winkel "&(zzsg)&" = "&string(round(zzw,2))&"°"
EndFunc
