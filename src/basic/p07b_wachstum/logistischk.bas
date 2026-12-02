## name: logistischk
## gruppe: 29
## syntax: logistischk(α,ω,k,t,Xt)
## kurz: Logistisch X(t)=α·ω/(α+(ω−α)·e^(−ω·k·t)), gesucht = x
## param: α | Anfangspopulation X(0) (größer als 0) | 10
## param: ω | obere Schranke, Maximalpopulation (größer als 0) | 500
## param: k | Konstante k (größer als 0) | 0.001
## param: t | Zeit | 5
## param: Xt | Population X(t) zur Zeit t (größer als 0) | x
## beispiel: logistischk(10,500,0.001,5,x)
## hinweis: Entspricht der Form S/(1+…·e^(−λ·t)) mit S=ω, N0=α, λ=ω·k. Ist ω gesucht, wird numerisch gelöst (t größer als 0)
Define LibPub logistischk(zzal,zzom,zzk,zzt,zzxt)=Func
©logistischk(α,ω,k,t,Xt): X(t)=α·ω/(α+(ω−α)·e^(−ω·k·t)) – gesucht = x
Local zzmo,zzu,zzneg,zza,zzw,zzb,zzc,zzd,zzr,zze,zzh,zzlo,zzhi
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzal)="x" Then
zzu:=zzu+1
Else
If zzal<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzom)="x" Then
zzu:=zzu+1
Else
If zzom<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzk)="x" Then
zzu:=zzu+1
Else
If zzk<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zzxt)="x" Then
zzu:=zzu+1
Else
If zzxt<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: α, ω, k und X(t) müssen größer als 0 sein"
EndIf
zza:=zzal
zzw:=zzom
zzb:=zzk
zzc:=zzt
zzd:=zzxt
If string(zzxt)="x" Then
zzh:=zzal+(zzom-zzal)*exp(0-zzom*zzk*zzt)
If zzh<=0 Then
Return "Fehler: für diese Werte gibt es keine Lösung"
EndIf
zzd:=zzal*zzom/zzh
ElseIf string(zzal)="x" Then
zze:=exp(0-zzom*zzk*zzt)
zzh:=zzom-zzxt+zzxt*zze
If zzh=0 Then
Return "Fehler: für diese Werte gibt es keine Lösung"
EndIf
zza:=zzxt*zzom*zze/zzh
If zza<=0 Then
Return "Fehler: keine Lösung (α wäre nicht größer als 0)"
EndIf
ElseIf string(zzom)="x" Then
If zzt<=0 Then
Return "Fehler: ist ω gesucht, muss t größer als 0 sein"
EndIf
If zzxt=zzal Then
zzw:=zzal
Else
If zzxt>zzal Then
zzlo:=zzxt
zzhi:=max(2*zzxt,ln(2*zzxt/zzal)/(zzk*zzt))
Else
zzh:=zzk*zzt
If 1/zzxt>=zzh+1/zzal Then
Return "Fehler: keine Lösung (X(t) ist zu klein für diese Werte von α, k und t)"
EndIf
zzlo:=(zzh+1/zzal-1/zzxt)/(zzh^2/2+zzh/zzal)
zzhi:=zzxt
EndIf
zzr:=nSolve(zzal*yy1/(zzal+(yy1-zzal)*exp(0-yy1*zzk*zzt))=zzxt,yy1=(zzlo+zzhi)/2,zzlo,zzhi)
If getType(zzr)/="NUM" Then
Return "Fehler: ω konnte nicht numerisch bestimmt werden"
EndIf
zzw:=zzr
EndIf
Else
If zzom=zzal Then
Return "Fehler: α und ω dürfen nicht gleich sein (X ist dann konstant)"
EndIf
If zzxt=zzom Then
Return "Fehler: X(t)=ω wird nie erreicht (ω ist die Schranke)"
EndIf
zzr:=zzxt*(zzom-zzal)/(zzal*(zzom-zzxt))
If zzr<=0 Then
Return "Fehler: X(t) muss zwischen α und ω liegen (wird sonst nie erreicht)"
EndIf
If string(zzk)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (k ist dann nicht bestimmt)"
EndIf
zzb:=ln(zzr)/(zzom*zzt)
If zzb<=0 Then
Return "Fehler: X(t) muss zwischen α und ω liegen (sonst wäre k nicht größer als 0)"
EndIf
Else
zzc:=ln(zzr)/(zzom*zzk)
EndIf
EndIf
If zzw>zza Then
Return ["α",zza;"ω",zzw;"k",zzb;"t",zzc;"X(t)",zzd;"λ=ω·k",zzw*zzb;"Wendezeit tw",ln((zzw-zza)/zza)/(zzw*zzb);"X(tw)=ω/2",zzw/2]
EndIf
Return ["α",zza;"ω",zzw;"k",zzb;"t",zzc;"X(t)",zzd;"λ=ω·k",zzw*zzb;"Wendezeit tw","keine (α≥ω)"]
EndFunc
