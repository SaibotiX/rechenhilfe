## name: kapitalwert
## gruppe: 22
## syntax: kapitalwert(A0,R,i)
## kurz: Kapitalwert C0=−A0+R1/(1+i)+R2/(1+i)^2+…+Rn/(1+i)^n
## param: A0 | Anschaffungskosten | 80000
## param: R | Rückflüsse R1, R2, …, Rn der Jahre 1 bis n als Liste | {30000,35000,40000}
## param: i | kalkulatorischer Zinssatz (0.08 = 8 %) | 0.08
## beispiel: kapitalwert(80000,{30000,35000,40000},0.08)
## hinweis: C0 > 0: Investition lohnt sich bei Zinssatz i. Rückflüsse Rt=Et−At: rueckfluesse
Define LibPub kapitalwert(zza0,zzr,zzi)=Func
©kapitalwert(A0,R,i): C0=−A0+Σ Rt/(1+i)^t (R = Liste R1…Rn)
Local zzmo,zzj,zzs
zzmo:=setMode(5,2)
If getType(zzr)="NUM" Then
Return "Fehler: die Rückflüsse R als Liste eingeben, z. B. {30000,35000,40000}"
EndIf
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 8 % = 0.08)"
EndIf
zzs:=0-zza0
For zzj,1,dim(zzr)
zzs:=zzs+zzr[zzj]*(1+zzi)^(0-zzj)
EndFor
Return zzs
EndFunc
