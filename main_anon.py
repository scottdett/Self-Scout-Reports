import functions as func
import pandas as pd
import os

color_codes = ('#056605','#B21807','#6A287E') #Green, Red, Purple
color_codes_rp = ('#000000','#D4BF91') #Army colors; Black, Gold
color_codes_dist = ('#056605','#B21807','#6A287E',"#150EE0") #Green, Red, Purple, Blue
figFolder = 'Charts/'
os.makedirs(figFolder,exist_ok=True)

df = func.getData(fileName='2025 GAME DATA')
df = func.cleanProcessData(df)
# df.to_csv('check.csv')

pdf = func.createPDFwithCoverPage('Team',2025,'Team LOGO.png')
pdf = func.createWriteupPage(pdf,'Data Notes')

fig0 = func.createEfficiencybyGameChart(df,color_codes=color_codes)
fig0.savefig(figFolder+'Efficiency by Game.png',bbox_inches="tight")

fig1 = func.createPlaysbyDown(df)
fig1.savefig(figFolder+'Plays by Down.png',bbox_inches="tight")

fig2 = func.createEfficiencybyDown(df,color_codes=color_codes)
fig2.savefig(figFolder+'Eff by Down.png',bbox_inches="tight")

fig3 = func.createBaseDownCalls(df)
fig3.savefig(figFolder+'Base Down Calls.png',bbox_inches="tight")

fig4 = func.createBaseDownCallsRP(df,color_codes_rp=color_codes_rp)
fig4.savefig(figFolder+'Base Down Calls RP.png',bbox_inches="tight")

fig4 = func.createBaseDownCallsRed(df,color_codes_rp=color_codes_rp)
fig4.savefig(figFolder+'Base Down Calls Red.png',bbox_inches="tight")

fig5 = func.createBaseDownEfficiencybyCall(df,color_codes=color_codes)
fig5.savefig(figFolder+'Base Down Eff by Call.png',bbox_inches="tight")

fig5 = func.createBaseDownEfficiencybyRed(df,color_codes=color_codes)
fig5.savefig(figFolder+'Base Down Eff by Red.png',bbox_inches="tight")

fig6 b= func.createBaseDownEfficiencybyCallRP(df,color_codes=color_codes)
fig6.savefig(figFolder+'Base Down Eff by Call RP.png',bbox_inches="tight")

fig7 = func.create3rdDownCalls(df)
fig7.savefig(figFolder+'3rd Down Calls.png',bbox_inches="tight")

fig8 = func.create3rdDownDist(df)
fig8.savefig(figFolder+'3rd Down Dist.png',bbox_inches="tight")

fig9 = func.create3rdDownCallsRP(df,color_codes_rp=color_codes_rp)
fig9.savefig(figFolder+'3rd Down Calls RP.png',bbox_inches="tight")

fig11 = func.create3rdDownCallsDistRP(df,color_codes_rp=color_codes_rp)
fig11.savefig(figFolder+'3rd Down Calls by Dist.png',bbox_inches="tight")

fig12 = func.create3rdDownEfficiencybyCall(df,color_codes=color_codes)
fig12.savefig(figFolder+'3rd Down Eff by Call.png',bbox_inches="tight")

fig13 = func.create3rdDownEfficiencybyCallRP(df,color_codes=color_codes)
fig13.savefig(figFolder+'3rd Down Eff by Call RP.png',bbox_inches="tight")

fig14 = func.create3rdDownEfficiencybyCallDist(df,color_codes=color_codes)
fig14.savefig(figFolder+'3rd Down Eff Dist.png',bbox_inches="tight")

# fig10 = func.create3rdDownCallsDist(df,color_codes=color_codes_dist)
# fig10.savefig('3rd Down Calls by Dist.png',bbox_inches="tight")

fig10 = func.createFieldZoneCharts(df,color_codes)
fig10.savefig(figFolder+'Field Zone.png',bbox_inches="tight")

count1, rp1, eff1, rp_eff1 = func.compareStuntEff(df,"X",color_codes,color_codes_rp,"Base Down")
count1.savefig(figFolder+'BD X by Front & Stunt.png',bbox_inches="tight")
rp1.savefig(figFolder+'BD X by Front & Stunt RP.png',bbox_inches="tight")
eff1.savefig(figFolder+'BD X by Front & Stunt Eff.png',bbox_inches="tight")
rp_eff1.savefig(figFolder+'BD X by Front & Stunt Eff RP.png',bbox_inches="tight")

count2, rp2, eff2, rp_eff2 = func.compareStuntEff(df,"Y",color_codes,color_codes_rp,"Base Down")
count2.savefig(figFolder+'BD Y by Front & Stunt.png',bbox_inches="tight")
rp2.savefig(figFolder+'BD Y by Front & Stunt RP.png',bbox_inches="tight")
eff2.savefig(figFolder+'BD Y by Front & Stunt Eff.png',bbox_inches="tight")
rp_eff2.savefig(figFolder+'BD Y by Front & Stunt Eff RP.png',bbox_inches="tight")

count3, rp3, eff3, rp_eff3 = func.compareStuntEff(df,"Z",color_codes,color_codes_rp,"Base Down")
count3.savefig(figFolder+'BD Z by Front & Stunt.png',bbox_inches="tight")
rp3.savefig(figFolder+'BD Z by Front & Stunt RP.png',bbox_inches="tight")
eff3.savefig(figFolder+'BD Z by Front & Stunt Eff.png',bbox_inches="tight")
rp_eff3.savefig(figFolder+'BD Z by Front & Stunt Eff RP.png',bbox_inches="tight")

count4, rp4, eff4, rp_eff4 = func.comparePackageEff(df,color_codes,color_codes_rp,"3rd Down",('7-9','10+'))
count4.savefig(figFolder+'3rd Down by Package.png',bbox_inches="tight")
rp4.savefig(figFolder+'3rd Down by Package RP.png',bbox_inches="tight")
eff4.savefig(figFolder+'3rd Down by Package Eff.png',bbox_inches="tight")
rp_eff4.savefig(figFolder+'3rd Down by Package Eff RP.png',bbox_inches="tight")


pdf = func.createEfficiencybyGamePage(pdf,figFolder)
pdf = func.createFieldZonePages(pdf,figFolder)
pdf = func.createbyDownPage(pdf,figFolder)
pdf = func.createbyBaseDownPages(pdf,figFolder)
pdf = func.createbyRedPage(pdf,figFolder)
pdf = func.createWriteupPage(pdf, 'Base Down Points of Emphasis')
pdf = func.createby3rdDownPages(pdf,figFolder)
pdf = func.createComparePackagePages(pdf,'3rd Down',figFolder)
pdf = func.createWriteupPage(pdf, '3rd Down Points of Emphasis')
pdf = func.createCompareStuntPages(pdf,'X','Base Down',figFolder)
pdf = func.createCompareStuntPages(pdf,'Y','Base Down',figFolder)
pdf = func.createCompareStuntPages(pdf,'Z','Base Down',figFolder)
func.outputPDF(pdf,'Team',2025)
