## name: aenderung
## gruppe: 14
## syntax: aenderung(f,x,a,b)
## kurz: Änderungsmaße von f in [a;b]: absolut, relativ, %, Diff.-quotient
## param: f | Funktionsterm, z. B. x^2+1 | x^2+1
## param: x | Variable von f | x
## param: a | linke Intervallgrenze a | 1
## param: b | rechte Intervallgrenze b | 3
## beispiel: aenderung(x^2+1,x,1,3)
## hinweis: relativ = (f(b)-f(a))/f(a), in % = relativ·100, Differenzenquotient = (f(b)-f(a))/(b-a). Rechnet im Bogenmaß
Define LibPub aenderung(zzf,zzv,zza,zzb)=Func
©aenderung(f,x,a,b): absolute/relative Änderung, Differenzenquotient
Local zzmo,zzfa,zzfb,zzab,zzre,zzpr,zzdq,zzt
zzmo:=setMode(2,1)
zzfa:=limit(zzf,zzv,zza)
zzfb:=limit(zzf,zzv,zzb)
If string(zzfa)="undef" or string(zzfb)="undef" Then
Return "Fehler: f ist bei a oder bei b nicht definiert"
EndIf
zzab:=zzfb-zzfa
zzre:="nicht definiert (f(a) = 0)"
zzpr:=zzre
zzt:=approx(zzfa)
If getType(zzt)="NUM" Then
If zzt/=0 Then
zzre:=zzab/zzfa
zzpr:=100*zzre
EndIf
Else
zzre:=zzab/zzfa
zzpr:=100*zzre
EndIf
zzdq:="nicht definiert (b = a)"
zzt:=approx(zzb-zza)
If getType(zzt)="NUM" Then
If zzt/=0 Then
zzdq:=zzab/(zzb-zza)
EndIf
Else
zzdq:=zzab/(zzb-zza)
EndIf
Return ["f(a)",zzfa;"f(b)",zzfb;"abs. Änderung",zzab;"rel. Änderung",zzre;"rel. Änd. in %",zzpr;"Differenzenquot.",zzdq]
EndFunc
