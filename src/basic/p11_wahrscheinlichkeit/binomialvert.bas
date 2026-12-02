## name: binomialvert
## gruppe: 19
## syntax: binomialvert(n,p,k)
## kurz: Binomialverteilung: P(X=k), P(X≤k), P(X≥k) …, μ = n·p, σ², σ
## param: n | Anzahl der Versuche (natürliche Zahl ≥ 1) | 10
## param: p | Erfolgswahrscheinlichkeit pro Versuch (0 bis 1) | 0.3
## param: k | Anzahl der Erfolge (0 ≤ k ≤ n) | 3
## beispiel: binomialvert(10,0.3,3)
## hinweis: P(X=k) = (n über k)·p^k·(1−p)^(n−k). „höchstens k“ = P(X≤k), „mindestens k“ = P(X≥k), „weniger als k“ = P(X<k)
Define LibPub binomialvert(zzn,zzp,zzk)=Func
©binomialvert(n,p,k): Binomialverteilung P(X=k), P(X≤k), P(X≥k), μ, σ², σ
Local zzmo,zzm,zze,zzle,zzlt,zzge,zzgt,zzva
zzmo:=setMode(5,2)
If zzn<1 or fPart(zzn)/=0 Then
Return "Fehler: n (Anzahl der Versuche) muss eine natürliche Zahl ≥ 1 sein"
EndIf
If zzp<0 or zzp>1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
If zzk<0 or fPart(zzk)/=0 Then
Return "Fehler: k muss eine natürliche Zahl sein (0, 1, 2, …)"
EndIf
If zzk>zzn Then
Return "Fehler: k darf nicht größer als n sein"
EndIf
If zzp=0 or zzp=1 Then
zzm:=zzn*zzp
zze:=0
zzle:=0
zzlt:=0
zzge:=0
zzgt:=0
If zzm=zzk Then
zze:=1
EndIf
If zzm<=zzk Then
zzle:=1
EndIf
If zzm<zzk Then
zzlt:=1
EndIf
If zzm>=zzk Then
zzge:=1
EndIf
If zzm>zzk Then
zzgt:=1
EndIf
Else
zze:=binomPdf(zzn,zzp,zzk)
zzle:=binomCdf(zzn,zzp,0,zzk)
zzge:=binomCdf(zzn,zzp,zzk,zzn)
If zzk=0 Then
zzlt:=0
Else
zzlt:=binomCdf(zzn,zzp,0,zzk-1)
EndIf
If zzk=zzn Then
zzgt:=0
Else
zzgt:=binomCdf(zzn,zzp,zzk+1,zzn)
EndIf
EndIf
zzva:=zzn*zzp*(1-zzp)
Return ["P(X=k)",zze;"P(X≤k)",zzle;"P(X<k)",zzlt;"P(X≥k)",zzge;"P(X>k)",zzgt;"μ = n·p",zzn*zzp;"σ² = n·p·(1-p)",zzva;"σ",sqrt(zzva)]
EndFunc
