## name: umrechnen
## gruppe: 25
## syntax: umrechnen(w,von,nach)
## kurz: Einheiten umrechnen, auch zusammengesetzte wie mg/L oder km/h
## param: w | Zahlenwert | 1500
## param: von | Einheit vorher als Text in Anführungszeichen, z. B. ppm oder mg/L oder cm3 | "ppm"
## param: nach | Einheit nachher als Text in Anführungszeichen, z. B. g/kg oder μg/mL oder L | "g/kg"
## beispiel: umrechnen(1500,"ppm","g/kg")
## hinweis: Einheiten: km m dm cm mm μm nm; km2 ha a m2 dm2 cm2 mm2; m3 dm3 cm3 mm3 hl L dl cl mL μL nL (l oder L); t kg dag g mg μg ng; d h min s ms; mol mmol μmol; 1 % promille ppm ppb (μ auch als u)
Define LibPub umrechnen(zzw,zzvon,zznach)=Func
©umrechnen(w,von,nach): Einheiten umrechnen (von und nach in Anführungszeichen)
Local zzn,zzf,zzd,zzu,zzk,zzi,zzj,zzs,zzt,zzc,zzpos,zzfk,zzdk,zzfd,zzr
zzn:={"km","m","dm","cm","mm","um","nm"}
zzf:={10^3,1,10^(0-1),10^(0-2),10^(0-3),10^(0-6),10^(0-9)}
zzd:={1,1,1,1,1,1,1}
zzn:=augment(zzn,{"km2","ha","a","m2","dm2","cm2","mm2"})
zzf:=augment(zzf,{10^6,10^4,10^2,1,10^(0-2),10^(0-4),10^(0-6)})
zzd:=augment(zzd,{2,2,2,2,2,2,2})
zzn:=augment(zzn,{"m3","dm3","cm3","mm3","hl","l","dl","cl","ml","ul","nl"})
zzf:=augment(zzf,{1,10^(0-3),10^(0-6),10^(0-9),10^(0-1),10^(0-3),10^(0-4),10^(0-5),10^(0-6),10^(0-9),10^(0-12)})
zzd:=augment(zzd,{3,3,3,3,3,3,3,3,3,3,3})
zzn:=augment(zzn,{"t","kg","dag","g","mg","ug","ng"})
zzf:=augment(zzf,{10^6,10^3,10,1,10^(0-3),10^(0-6),10^(0-9)})
zzd:=augment(zzd,{10,10,10,10,10,10,10})
zzn:=augment(zzn,{"d","h","min","s","ms"})
zzf:=augment(zzf,{86400,3600,60,1,10^(0-3)})
zzd:=augment(zzd,{100,100,100,100,100})
zzn:=augment(zzn,{"mol","mmol","umol"})
zzf:=augment(zzf,{1,10^(0-3),10^(0-6)})
zzd:=augment(zzd,{1000,1000,1000})
zzn:=augment(zzn,{"1","%","promille","Promille","ppm","ppb"})
zzf:=augment(zzf,{1,10^(0-2),10^(0-3),10^(0-3),10^(0-6),10^(0-9)})
zzd:=augment(zzd,{0,0,0,0,0,0})
zzu:={zzvon,zznach}
zzfk:={1,1,1,1}
zzdk:={0,0,0,0}
For zzk,1,2
zzs:=zzu[zzk]
If when(zzs="",1,0,2)=2 Then
Return "Fehler: Einheiten als Text in Anführungszeichen eingeben"
EndIf
zzt:=""
For zzi,1,dim(zzs)
zzc:=mid(zzs,zzi,1)
If zzc="µ" or zzc="μ" Then
zzc:="u"
ElseIf zzc="L" Then
zzc:="l"
ElseIf zzc="²" Then
zzc:="2"
ElseIf zzc="³" Then
zzc:="3"
ElseIf zzc="^" or zzc=" " Then
zzc:=""
EndIf
zzt:=(zzt)&(zzc)
EndFor
zzpos:=inString(zzt,"/")
For zzi,1,2
If zzpos=0 Then
If zzi=1 Then
zzc:=zzt
Else
zzc:="1"
EndIf
ElseIf zzpos=1 or zzpos>=dim(zzt) Then
zzc:=""
ElseIf zzi=1 Then
zzc:=left(zzt,zzpos-1)
Else
zzc:=mid(zzt,zzpos+1)
EndIf
If zzc="" Then
Return "Fehler: es fehlt eine Einheit (leerer Text oder nichts vor oder nach dem Bruchstrich)"
EndIf
zzfd:=0
For zzj,1,dim(zzn)
If zzn[zzj]=zzc Then
zzfd:=1
zzfk[2*zzk-2+zzi]:=zzf[zzj]
zzdk[2*zzk-2+zzi]:=zzd[zzj]
EndIf
EndFor
If zzfd=0 Then
Return "Fehler: unbekannte Einheit "&(zzc)&" (Schreibweise wie km, m2, cm3, mL, mg/L, %)"
EndIf
EndFor
EndFor
If zzdk[1]-zzdk[2]/=zzdk[3]-zzdk[4] Then
Return "Fehler: die Einheiten passen nicht zusammen (verschiedene Größenarten)"
EndIf
zzr:=zzw*zzfk[1]*zzfk[4]/(zzfk[2]*zzfk[3])
If getType(zzr)="NUM" Then
If fPart(zzr)/=0 Then
Return approx(zzr)
EndIf
EndIf
Return zzr
EndFunc
