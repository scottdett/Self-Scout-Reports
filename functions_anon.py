import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import fpdf as p
from PIL import Image as img

def getData(fileName):
    df = pd.read_csv(fileName+'.csv')
    return df

def cleanProcessData(df):
    exclude_stunts = ## Dict with name of stunt & None to replace pass stunts called on field {'XXX':None,'YYY':None}
    down_map = {0:'Base Down', 1:'Base Down', 2:'Base Down', 3:'3rd Down', 4: '4th Down', 5:'2 Pt Conversion'}
    dist_map = {1:'1-3', 2:'1-3', 3:'1-3', 4:'4-6', 5: '4-6', 6:'4-6', 7:'7-9', 8: '7-9', 9:'7-9'}
    red_map = ## Dict with name of coverage & reduction/pressure num/coverage {'X':'BOUNDARY', 'Y':'FIELD','Z':'DROP 8'}

    df['STUNT'].replace(exclude_stunts,inplace=True)
    df['Call'] = df['BLITZ'].fillna('') + ' ' + df['Cover Played'].fillna('')
    df['Call'] = df['Call'].str.replace(r'\s+', ' ',regex=True).str.strip()
    
    df['Call long'] = df['FRONT'].fillna('') + ' ' + df['STUNT'].fillna('') + ' ' + df['BLITZ'].fillna('') + ' ' + df['Cover Played'].fillna('')
    df['Call long'] = df['Call long'].str.replace(r'\s+', ' ',regex=True).str.strip()


    df['Down Group'] = df['DN'].map(down_map)
    df['Dist Group'] = df['DIST'].map(dist_map).fillna('10+')

    # create adjPF column to normalize field position and help create field zones; -1 = 99, 1 = 1
    def createadjFP(row):
        if row['FP'] < 0:
            return row['FP']+100
        else:
            return row['FP']

    df['adjFP'] = df.apply(createadjFP,axis=1)
    
    # determine field zones
    def createFieldZones(row):
        if row['adjFP'] < 5:
            return 'GOAL LINE'
        elif row['adjFP'] <= 20:
            return 'RED ZONE'
        elif row['adjFP'] <= 35:
            return '4 DOWN TERRITORY'
        elif row['adjFP'] <= 50:
            return 'SHOT TERRITORY'
        elif row['adjFP'] <= 80:
            return 'OPEN FIELD'
        else:
            return 'COMING OUT'
        
    def createFieldRanges(row):
        if row['adjFP'] < 5:
            return '+4 to 0'
        elif row['adjFP'] <= 20:
            return '+20 to +4'
        elif row['adjFP'] <= 35:
            return '+35 to +21'
        elif row['adjFP'] <= 50:
            return '50 to +36'
        elif row['adjFP'] <= 80:
            return '-20 to -49'
        else:
            return '-1 to -19'
        
    df['Field Zone'] = df.apply(createFieldZones,axis=1)
    df['Field Range'] = df.apply(createFieldRanges,axis=1)

    df['Week'] = df['Name'].str.extract(r' (.*?) A').astype(int)

    df['Game'] = df['Name'].str.extract(r'VS (.*?),')
    df['Game'] = df['Game'].str.replace(' BUTT','')

    df = df[df['RP'].isin(['R','P'])]
    df = df[df['EFFIC_D'].isin(['Y','N'])]

    df['Coverage Type'] = 'N/A'

    conditions = [df['Package']=='RECON',(df['FP'] < 20) & (df['FP'] > 0)]
    choices = ['RECON','REDZONE']
    df['Reduction'] = np.select(conditions,choices,default=df['Cover Played'].map(red_map))
    # np.where(df['Cover Played']=='RECON','RECON',df['Cover Played'].map(red_map))

    return df

def createPDFwithCoverPage(teamName,year,logoFile):
    class FPDF(p.FPDF):
        def footer(self):
            self.set_font('Helvetica','',16)
            self.set_xy(-20,-20)
            pageNum = self.page_no()

            if pageNum > 1:
                self.cell(0,10,str(pageNum-1))

    #initialize chart style
    plt.style.use('seaborn-v0_8-dark')

    pdf = FPDF('l')
    pdf.set_font('Helvetica','B',32)
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)
    pdf.multi_cell(0,45,teamName.upper()+' FOOTBALL DEFENSE SELF SCOUT '+str(year),align='C')

    im = img.open(logoFile)
    i_w, i_h = im.size

    pdf.image(logoFile,w=100,x=(w/2)-50,y=(h/2)-((100*i_h/i_w)/2))

    pdf.set_xy(10,1+h-(h/4))

    pdf.set_font('Helvetica','B',24)
    pdf.cell(0,30,'SCOTT DETTLOFF SCOUTING REPORTS',align='c')

    # pdf.output(teamName.upper()+' SCOUTING REPORT '+str(year)+'.pdf')

    return pdf

def createEfficiencyColumns (df):
    if 'P' not in df.columns:
        df['P'] = 0

    df['Efficient'] = df['Y']/(df['Y']+df['N']+df['P'])
    df['Not Efficient'] = df['N']/(df['Y']+df['N']+df['P'])
    df['Penalty'] = df['P']/(df['Y']+df['N']+df['P'])
    return df

def addWhiteBarLabels (chart,fmt_str):
    for container in chart.containers:
        labels = chart.bar_label(container,fmt=fmt_str,label_type='center',color='#FFFFFF')

        for l in labels:
            if l.get_text() == '0%' or l.get_text() == ' 0': l.set_visible(False)
    return chart

def createEfficiencybyGameChart(df,color_codes):
    dns = pd.pivot_table(df,index=('Game','Week'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    dns = createEfficiencyColumns(dns)
    dns = dns.sort_values(by='Week',ascending=False)
    dns_barh = dns[['Game','Efficient','Not Efficient']]

    chart = dns_barh.plot('Game',kind='barh',stacked=True,color=color_codes,figsize=(10,5.5))
    plt.title('2025 Efficiency by Game',fontsize=18,fontweight='bold')
    plt.xlabel('')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.2,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    return chart.get_figure()

def createPlaysbyDown(df):
    dns = pd.pivot_table(df,index='Down Group',values='#',aggfunc='count').reset_index().fillna(0)
    dns_barh = dns[['Down Group','#']]
    dns_barh = dns_barh.iloc[[0,2,1,3]]

    chart = dns_barh.plot('Down Group',kind='barh',figsize=(4,4.5),legend=False)
    plt.title('2025 Plays by Down',fontsize=16,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('Down')
    plt.xticks(fontsize=9)
    plt.yticks(fontsize=9)

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def createEfficiencybyDown(df,color_codes):
    dns = pd.pivot_table(df,index='Down Group',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    dns = createEfficiencyColumns(dns)
    dns_barh = dns[['Down Group','Efficient','Not Efficient']]
    dns_barh = dns_barh.iloc[[0,2,1,3]]

    chart = dns_barh.plot('Down Group',kind='barh',stacked=True,color=color_codes,figsize=(4,5))
    plt.title('2025 Efficiency by Down',fontsize=18,fontweight='bold')
    plt.xlabel('')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.5,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    return chart.get_figure()

def createBaseDownCalls (df):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call']]
    bd = pd.pivot_table(bd_calls,index='Call',values='#',aggfunc='count').reset_index().fillna(0)
    bd = bd.sort_values(by=['#','Call'],ascending=True)
    bd = bd[bd['#']>=5]

    chart = bd.plot('Call',kind='barh',figsize=(6,13),legend=False)
    plt.title('2025 Base Down Calls',fontsize=18,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('Call')

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def createBaseDownCallsRed (df,color_codes_rp):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Reduction']]
    dns = pd.pivot_table(bd_calls,index='Reduction',values='#',aggfunc='count').reset_index().fillna(0)
    dns = dns[ ~dns['Reduction'].isin(['REDZONE','VICTORY','CRASH'])]
    dns_barh = dns[['Reduction','#']].sort_values(by='#', ascending=True)
    # dns_barh = dns_barh.iloc[[0,2,1,3]]

    chart = dns_barh.plot('Reduction',kind='barh',figsize=(4,5),legend=False)
    plt.title('2025 Base Down Calls by Reduction',fontsize=16,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('')
    plt.xticks(fontsize=9)
    plt.yticks(fontsize=9)

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def createBaseDownEfficiencybyRed(df,color_codes):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Reduction','EFFIC_D']]
    bd = pd.pivot_table(bd_calls,index='Reduction',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    bd = bd[~bd['Reduction'].isin(['REDZONE','VICTORY','CRASH'])]
    bd = createEfficiencyColumns(bd)
    bd['Count'] = bd['Y']+bd['N']
    bd = bd.sort_values(by=['Count'],ascending=True)
    bd_barh = bd[['Reduction','Efficient','Not Efficient']][bd['Count']>=5]

    chart = bd_barh.plot('Reduction',kind='barh',stacked=True,color=color_codes,figsize=(4,5),legend=True)
    plt.title('2025 Base Down Efficiency by Reduction',fontsize=18,fontweight='bold')
    plt.xlabel('')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.45,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    return chart.get_figure()

def createBaseDownCallsRP(df,color_codes_rp):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','RP']]
    bd = pd.pivot_table(bd_calls,index='Call',values='#',columns='RP',aggfunc='count').reset_index().fillna(0)
    bd['Count'] = bd['R']+bd['P']
    bd = bd.sort_values(by=['Count','Call'],ascending=True)
    bd_barh = bd[['Call','R','P']][bd['Count']>=5]

    chart = bd_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,figsize=(6,16))
    plt.title('2025 Base Down Calls by RP',fontsize=18,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.15,1))

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def createBaseDownEfficiencybyCall(df,color_codes):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','EFFIC_D']]
    bd = pd.pivot_table(bd_calls,index='Call',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    bd = createEfficiencyColumns(bd)
    bd['Count'] = bd['Y']+bd['N']+bd['P']
    bd = bd.sort_values(by=['Count','Call'],ascending=True)
    bd_barh = bd[['Call','Efficient','Not Efficient']][bd['Count']>=5]

    chart = bd_barh.plot('Call',kind='barh',stacked=True,color=color_codes,figsize=(6,13),legend=True)
    plt.title('2025 Base Down Efficiency by Call',fontsize=18,fontweight='bold')
    plt.xlabel('')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.33,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    return chart.get_figure()

def createBaseDownEfficiencybyCallRP(df,color_codes):
    bd_calls = df[(df['DN'] < 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','RP','EFFIC_D']]
    bd = pd.pivot_table(bd_calls,index=('Call','RP'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    
    #Create dataframe used to sort bd_barh_run & bd_barh_pass
    bd_sort = pd.pivot_table(bd_calls,index='Call',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    
    bd = createEfficiencyColumns(bd)
    bd['Count'] = bd['Y']+bd['N']+bd['P']
    bd = bd.sort_values(by=['Count','Call'],ascending=True)
    
    #Properly count & format sort df
    bd_sort = createEfficiencyColumns(bd_sort)
    bd_sort['Count'] = bd_sort['Y']+bd_sort['N']+bd_sort['P']
    bd_sort = bd_sort.sort_values(by='Count',ascending=True)
    bd_sort = bd_sort[['Call','Efficient','Not Efficient']][bd_sort['Count']>=5]
    
    bd_rp_barh = bd[['Call','RP','Efficient','Not Efficient']]
    bd_barh_run = bd_rp_barh[bd_rp_barh['RP']=='R'].set_index('Call').reindex(bd_sort['Call']).reset_index()
    bd_barh_pass = bd_rp_barh[bd_rp_barh['RP']=='P'].set_index('Call').reindex(bd_sort['Call']).reset_index()

    fig, ax = plt.subplots(1,2,figsize=(9.5,12))

    chart1 = bd_barh_run.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[0]#,title='2025 Base Down Run Efficiency by Call'
                            ,xlabel='',ylabel='',legend=False)
    ax[0].set_title('2025 Base Down Run Efficiency by Call',fontsize=16,fontweight='bold')
    chart1.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart1 = addWhiteBarLabels(chart1,lambda v: f'{v:.0%}')

    chart2 = bd_barh_pass.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[1]#,title='2025 Base Down Pass Efficiency by Call'
                            ,xlabel='',ylabel='',legend=False)
    ax[1].set_title('2025 Base Down Pass Efficiency by Call',fontsize=16,fontweight='bold')
    chart2.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart2 = addWhiteBarLabels(chart2,lambda v: f'{v:.0%}')
    
    plt.tight_layout()
    return fig

def create3rdDownCalls(df):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call']]
    thrd = pd.pivot_table(thrd_calls,index='Call',values='#',aggfunc='count').reset_index().fillna(0)
    thrd = thrd.sort_values(by='#',ascending=True)
    thrd = thrd[thrd['#']>=3]

    chart = thrd.plot('Call',kind='barh',figsize=(6,13),legend=False)
    plt.title('2025 3rd Down Calls',fontsize=18,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('Call')

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def create3rdDownDist(df):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Dist Group']]
    thrd = pd.pivot_table(thrd_calls,index='Dist Group',values='#',aggfunc='count').reset_index().fillna(0)
    thrd = thrd.sort_values(by='#',ascending=True)
    thrd = thrd[thrd['#']>=3]
    
    chart = thrd.plot('Dist Group',kind='barh',figsize=(6,12),legend=False)
    plt.title('2025 3rd Down Plays by Dist',fontsize=18,fontweight='bold')
    plt.xlabel('Plays')
    plt.ylabel('Distance to Go')

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def create3rdDownCallsRP(df,color_codes_rp):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','RP']]
    thrd = pd.pivot_table(thrd_calls,index='Call',values='#',columns='RP',aggfunc='count').reset_index().fillna(0)
    thrd['Count'] = thrd['R']+thrd['P']
    thrd = thrd.sort_values(by='Count',ascending=True)
    thrd_barh = thrd[['Call','R','P']][thrd['Count']>=3]

    chart = thrd_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,figsize=(6,16))
    plt.title('2025 3rd Down Calls by RP',fontsize=18,fontweight='bold')
    plt.xlabel('Count')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.15,1))

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def create3rdDownCallsDist(df,color_codes):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','Dist Group']]
    thrd = pd.pivot_table(thrd_calls,index='Call',values='#',columns='Dist Group',aggfunc='count').reset_index().fillna(0)
    thrd['Count'] = thrd['1-3']+thrd['4-6']+thrd['7-9']+thrd['10+']
    thrd = thrd.sort_values(by='Count',ascending=True)
    thrd_barh = thrd[['Call','1-3','4-6','7-9','10+']][thrd['Count']>=3]
    
    chart = thrd_barh.plot('Call',kind='barh',stacked=True,color=color_codes,figsize=(6,12))
    plt.title('2025 3rd Down Calls by Dist',fontsize=18,fontweight='bold')
    plt.xlabel('Count')
    plt.ylabel('Call')
    plt.legend(loc='upper right',bbox_to_anchor=(1.2,1))

    chart = addWhiteBarLabels(chart,'% .0f')

    return chart.get_figure()

def create3rdDownCallsDistRP(df,color_codes_rp):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','RP','Dist Group']]
    thrd = pd.pivot_table(thrd_calls,index=('Call','Dist Group'),values='#',columns='RP',aggfunc='count').reset_index().fillna(0)
    thrd['Count'] = thrd['R']+thrd['P']
    thrd = thrd[['Call','Dist Group','R','P','Count']]

    # thrd_barh = thrd[['Call','Dist Group','R','P']]
    thrd_shrt_barh = thrd[thrd['Dist Group']=='1-3'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_med_barh = thrd[thrd['Dist Group']=='4-6'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_long_barh = thrd[thrd['Dist Group']=='7-9'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_xl_barh = thrd[thrd['Dist Group']=='10+'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)

    fig, ax = plt.subplots(1,4,figsize=(27,9))

    chart1 = thrd_shrt_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,ax=ax[0]
                            ,xlabel='Plays',ylabel='',legend=False)
    ax[0].set_title('2025 3rd & 1-3 Calls',fontsize=16,fontweight='bold')

    chart1 = addWhiteBarLabels(chart1,'% .0f')

    chart2 = thrd_med_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,ax=ax[1]
                            ,xlabel='Plays',ylabel='',legend=False)
    ax[1].set_title('2025 3rd & 4-6 Calls',fontsize=16,fontweight='bold')

    chart2 = addWhiteBarLabels(chart2,'% .0f')

    chart3 = thrd_long_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,ax=ax[2]
                            ,xlabel='Plays',ylabel='',legend=False)
    ax[2].set_title('2025 3rd & 7-9 Calls',fontsize=16,fontweight='bold')

    chart3 = addWhiteBarLabels(chart3,'% .0f')

    chart4 = thrd_xl_barh.plot('Call',kind='barh',stacked=True,color=color_codes_rp,ax=ax[3]
                            ,xlabel='Plays',ylabel='',legend=True)
    ax[3].set_title('2025 3rd & 10+ Calls',fontsize=16,fontweight='bold')
    ax[3].legend(loc='upper right',bbox_to_anchor=(1.2,1.02))

    chart4 = addWhiteBarLabels(chart4,'% .0f')
    
    plt.tight_layout()
    return fig

def create3rdDownEfficiencybyCall(df,color_codes):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','EFFIC_D']]
    thrd = pd.pivot_table(thrd_calls,index='Call',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    thrd = createEfficiencyColumns(thrd)
    thrd['Count'] = thrd['Y']+thrd['N']+thrd['P']
    thrd = thrd.sort_values(by='Count',ascending=True)
    thrd_barh = thrd[['Call','Efficient','Not Efficient']][thrd['Count']>=3]
    
    chart = thrd_barh.plot('Call',kind='barh',stacked=True,color=color_codes,figsize=(6,13))
    plt.title('2025 3rd Down Efficiency by Call',fontsize=18,fontweight='bold')
    plt.xlabel('')
    plt.ylabel('')
    plt.legend(loc='upper right',bbox_to_anchor=(1.33,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    return chart.get_figure()

def create3rdDownEfficiencybyCallRP(df,color_codes):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','RP','EFFIC_D']]
    thrd = pd.pivot_table(thrd_calls,index=('Call','RP'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)

    #Create dataframe used to sort bd_barh_run & bd_barh_pass
    thrd_sort = pd.pivot_table(thrd_calls,index='Call',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)

    thrd = createEfficiencyColumns(thrd)
    thrd['Count'] = thrd['Y']+thrd['N']+thrd['P']
    thrd = thrd.sort_values(by='Count',ascending=True)

    #Properly count & format sort df
    thrd_sort = createEfficiencyColumns(thrd_sort)
    thrd_sort['Count'] = thrd_sort['Y']+thrd_sort['N']+thrd_sort['P']
    thrd_sort = thrd_sort.sort_values(by='Count',ascending=True)
    thrd_sort = thrd_sort[['Call','Efficient','Not Efficient']][thrd_sort['Count']>=3]

    thrd_barh = thrd[['Call','Efficient','Not Efficient']][thrd['Count']>=3]
    thrd_rp_barh = thrd[['Call','RP','Efficient','Not Efficient']]
    thrd_barh_run = thrd_rp_barh[thrd_rp_barh['RP']=='R'].set_index('Call').reindex(thrd_sort['Call']).reset_index()
    thrd_barh_pass = thrd_rp_barh[thrd_rp_barh['RP']=='P'].set_index('Call').reindex(thrd_sort['Call']).reset_index()

    fig, ax = plt.subplots(1,2,figsize=(9.5,12))

    chart1 = thrd_barh_run.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[0]
                            ,xlabel='',ylabel='',legend=False)
    ax[0].set_title('2025 3rd Down Run Efficiency by Call',fontsize=16,fontweight='bold')
    chart1.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart1 = addWhiteBarLabels(chart1,lambda v: f'{v:.0%}')

    chart2 = thrd_barh_pass.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[1]
                            ,xlabel='', ylabel='',legend=False)
    ax[1].set_title('2025 3rd Down Pass Efficiency by Call',fontsize=16,fontweight='bold')
    chart2.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart2 = addWhiteBarLabels(chart2,lambda v: f'{v:.0%}')

    plt.tight_layout()

    return fig

def create3rdDownEfficiencybyCallDist(df,color_codes):
    thrd_calls = df[(df['DN'] == 3) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Call','Dist Group','EFFIC_D']]
    thrd = pd.pivot_table(thrd_calls,index=('Call','Dist Group'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)

    thrd = createEfficiencyColumns(thrd)
    thrd['Count'] = thrd['Y']+thrd['N']+thrd['P']

    thrd_barh = thrd[['Call','Dist Group','Efficient','Not Efficient','Count']]
    thrd_shrt_barh = thrd_barh[thrd_barh['Dist Group']=='1-3'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_med_barh = thrd_barh[thrd_barh['Dist Group']=='4-6'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_long_barh = thrd_barh[thrd_barh['Dist Group']=='7-9'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    thrd_xl_barh = thrd_barh[thrd_barh['Dist Group']=='10+'].sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)

    fig, ax = plt.subplots(1,4,figsize=(27,9))

    chart1 = thrd_shrt_barh.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[0],xlabel='',ylabel='Call',legend=False)
    ax[0].set_title('2025 3rd & 1-3 Efficiency by Call',fontsize=14,fontweight='bold')
    chart1.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart1 = addWhiteBarLabels(chart1,lambda v: f'{v:.0%}')

    chart2 = thrd_med_barh.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[1],xlabel='',legend=False)
    ax[1].set_title('2025 3rd & 4-6 Efficiency by Call',fontsize=14,fontweight='bold')
    ax[1].set_ylabel('')
    chart2.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart2 = addWhiteBarLabels(chart2,lambda v: f'{v:.0%}')

    chart3 = thrd_long_barh.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[2],xlabel='',ylabel='Call',legend=False)
    ax[2].set_title('2025 3rd & 7-9 Efficiency by Call',fontsize=14,fontweight='bold')
    ax[2].set_ylabel('')
    chart3.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart3 = addWhiteBarLabels(chart3,lambda v: f'{v:.0%}')

    chart4 = thrd_xl_barh.plot('Call',kind='barh',stacked=True,color=color_codes,ax=ax[3],xlabel='',legend=True)
    ax[3].set_title('2025 3rd & 10+ Efficiency by Call',fontsize=14,fontweight='bold')
    ax[3].set_ylabel('')
    ax[3].legend(loc='upper right',bbox_to_anchor=(1.3,1.02))
    chart4.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart4 = addWhiteBarLabels(chart4,lambda v: f'{v:.0%}')

    plt.tight_layout()

    return fig

def createFieldZoneCharts(df,color_codes):
    fz = pd.pivot_table(df,index='Field Zone',values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    fz = createEfficiencyColumns(fz)
    fz_barh = fz[['Field Zone','Efficient','Not Efficient']]
    table_data = df[['Field Zone','Field Range']].drop_duplicates().reset_index(drop=True)

    # sort table & chart
    fz_sort_map = {'GOAL LINE':1,'RED ZONE':2,'4 DOWN TERRITORY':3,'SHOT TERRITORY':4,'OPEN FIELD':5,'COMING OUT':6}
    
    table_data = table_data.sort_values(by='Field Zone',key=lambda x: x.map(fz_sort_map))
    fz_barh = fz_barh.sort_values(by='Field Zone',key=lambda x: x.map(fz_sort_map),ascending=False)

    cell_text = table_data.values
    col_labels = table_data.columns

    fig, ax = plt.subplots(1,2,figsize=(10,4.5))

    ax[0].axis('off')
    table = ax[0].table(cellText=cell_text,colLabels = col_labels, loc='center',cellLoc='center')
    table.scale(1,2.5)
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    
    chart = fz_barh.plot('Field Zone',kind='barh',stacked=True,ax=ax[1],color=color_codes)
    ax[1].set_title('2025 Efficiency by Field Zone',fontsize=18,fontweight='bold')
    ax[1].set_xlabel('')
    ax[1].set_ylabel('')
    ax[1].legend(loc='upper right',bbox_to_anchor=(1.4,1))
    chart.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart = addWhiteBarLabels(chart,lambda v: f'{v:.0%}')

    plt.tight_layout()

    return fig

def compareStuntEff(df,coverPlayed,color_codes,color_codes_rp,downGroup):
    data = df[(df['Cover Played']==coverPlayed) & (df['Down Group']==downGroup)][['#','Call long','RP','EFFIC_D']]
    
    # Create Count Chart
    count = pd.pivot_table(data,index='Call long',values='#',aggfunc='count').reset_index().sort_values(by='#',ascending=True)
    count = count[count['#']>3]

    chart1 = count.plot('Call long',kind='barh',xlabel='Plays',ylabel='',figsize=(4,4.5),legend=False)
    plt.title(downGroup + ' ' + coverPlayed+' Plays',fontsize=18,fontweight='bold')
    # Fix bug where xticks had ".0" attached
    chart1.xaxis.set_major_locator(mtick.MaxNLocator(integer=True))

    chart1 = addWhiteBarLabels(chart1,'% .0f')

    # Create RP Count Chart
    rp = pd.pivot_table(data,index='Call long',values='#',columns='RP',aggfunc='count').reset_index().fillna(0)
    rp['Count'] = rp['R']+rp['P']
    rp_barh = rp[['Call long','R','P','Count']][rp['Count']>3].sort_values(by='Count',ascending=True).drop(columns="Count",inplace=False)

    chart2 = rp_barh.plot('Call long',kind='barh',stacked=True,xlabel='Plays',ylabel='',figsize=(3,6),color=color_codes_rp,legend=False)
    plt.title(downGroup + ' ' + coverPlayed+' Plays',fontsize=14,fontweight='bold')
    plt.legend(loc='upper right',bbox_to_anchor=(1.3,1))
    chart2.xaxis.set_major_locator(mtick.MaxNLocator(integer=True))

    chart2 = addWhiteBarLabels(chart2,'% .0f')

    # Create Efficiency Chart
    comp = pd.pivot_table(data,index="Call long",values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    comp = createEfficiencyColumns(comp)
    comp['Count'] = comp['Y']+comp['N']+comp['P']
    comp_barh = comp[['Call long','Efficient','Not Efficient','Count']][comp['Count']>3].sort_values(by='Count',ascending=True).drop(columns="Count",inplace=False)

    chart3 = comp_barh.plot('Call long',kind='barh',stacked=True,color=color_codes,xlabel='',ylabel='',figsize=(3.5,4.5),legend=True)
    plt.title(downGroup + ' ' + coverPlayed+' Efficiency',fontsize=18,fontweight='bold')
    plt.legend(loc='upper right',bbox_to_anchor=(1.5,1))
    chart3.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart3 = addWhiteBarLabels(chart3,lambda v: f'{v:.0%}')

    # Create Efficiency by RP Chart
    rp_comp = pd.pivot_table(data,index=('Call long','RP'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    rp_comp = createEfficiencyColumns(rp_comp)
    rp_comp['Count'] = comp['Y']+comp['N']+comp['P']
    rp_comp_barh = rp_comp[['Call long','RP','Efficient','Not Efficient']]
    #reindex on comp dataframe above to sort Call long; reindex also imposes the >3 count
    rp_comp_barh_run = rp_comp_barh[rp_comp_barh['RP']=='R'].set_index('Call long').reindex(comp_barh['Call long']).reset_index()#.sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    rp_comp_barh_pass = rp_comp_barh[rp_comp_barh['RP']=='P'].set_index('Call long').reindex(comp_barh['Call long']).reset_index()#.sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)

    fig, ax = plt.subplots(1,2,figsize=(9,6))

    chart4 = rp_comp_barh_run.plot('Call long',kind='barh',stacked=True,ax=ax[0],color=color_codes,xlabel='',ylabel='',legend=False)
    ax[0].set_title(downGroup + ' ' + coverPlayed+' Run Efficiency',fontsize=14,fontweight='bold')
    chart4.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart4 = addWhiteBarLabels(chart4,lambda v: f'{v:.0%}')

    chart5 = rp_comp_barh_pass.plot('Call long',kind='barh',stacked=True,ax=ax[1],color=color_codes,xlabel='',ylabel='',legend=True)
    ax[1].set_title(downGroup + ' ' + coverPlayed+' Pass Efficiency',fontsize=14,fontweight='bold')
    ax[1].legend(loc='upper right',bbox_to_anchor=(1.6,1))
    chart5.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart5 = addWhiteBarLabels(chart5,lambda v: f'{v:.0%}')

    plt.tight_layout()

    return chart1.get_figure(), chart2.get_figure(), chart3.get_figure(), fig

def comparePackageEff(df,color_codes,color_codes_rp,downGroup,distGroup):
    data = df[(df['Down Group']==downGroup) & (df['Dist Group'].isin(distGroup)) & (~df['Field Zone'].isin(['GOAL LINE','RED ZONE']))][['#','Package','RP','EFFIC_D']]
    data['Package'] = data['Package'].fillna('Base')
    
    # Create Count Chart
    count = pd.pivot_table(data,index='Package',values='#',aggfunc='count').reset_index().sort_values(by='#',ascending=True)
    count = count[count['#']>3]

    chart1 = count.plot('Package',kind='barh',xlabel='Plays',ylabel='',figsize=(4,5),legend=False)
    plt.title(downGroup + ' ' + ', '.join(distGroup) + ' Plays by Package',fontsize=16,fontweight='bold')
    # Fix bug where xticks had ".0" attached
    chart1.xaxis.set_major_locator(mtick.MaxNLocator(integer=True))

    chart1 = addWhiteBarLabels(chart1,'% .0f')

    # Create RP Count Chart
    rp = pd.pivot_table(data,index='Package',values='#',columns='RP',aggfunc='count').reset_index().fillna(0)
    rp['Package'] = rp['Package'].fillna('Base')
    rp['Count'] = rp['R']+rp['P']
    rp_barh = rp[['Package','R','P','Count']][rp['Count']>3].sort_values(by='Count',ascending=True).drop(columns="Count",inplace=False)

    chart2 = rp_barh.plot('Package',kind='barh',stacked=True,xlabel='Plays',ylabel='',figsize=(3,6),color=color_codes_rp,legend=False)
    plt.title(downGroup + ' ' + ', '.join(distGroup) + ' Plays by Package',fontsize=14,fontweight='bold')
    plt.legend(loc='upper right',bbox_to_anchor=(1.3,1))
    chart2.xaxis.set_major_locator(mtick.MaxNLocator(integer=True))

    chart2 = addWhiteBarLabels(chart2,'% .0f')

    # Create Efficiency Chart
    comp = pd.pivot_table(data,index="Package",values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    comp['Package'] = comp['Package'].fillna('Base')
    comp = createEfficiencyColumns(comp)
    comp['Count'] = comp['Y']+comp['N']+comp['P']
    comp_barh = comp[['Package','Efficient','Not Efficient','Count']][comp['Count']>3].sort_values(by='Count',ascending=True).drop(columns="Count",inplace=False)

    chart3 = comp_barh.plot('Package',kind='barh',stacked=True,color=color_codes,xlabel='',ylabel='',figsize=(4,5),legend=True)
    plt.title(downGroup + ' ' + ', '.join(distGroup) + ' Efficiency by Package',fontsize=16,fontweight='bold')
    plt.legend(loc='upper right',bbox_to_anchor=(1.5,1))
    chart3.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart3 = addWhiteBarLabels(chart3,lambda v: f'{v:.0%}')

    # Create Efficiency by RP Chart
    rp_comp = pd.pivot_table(data,index=('Package','RP'),values='#',columns='EFFIC_D',aggfunc='count').reset_index().fillna(0)
    rp_comp['Package'] = rp_comp['Package'].fillna('Base')
    rp_comp = createEfficiencyColumns(rp_comp)
    rp_comp['Count'] = comp['Y']+comp['N']+comp['P']
    rp_comp_barh = rp_comp[['Package','RP','Efficient','Not Efficient']]
    #reindex on comp dataframe above to sort Call long; reindex also imposes the >3 count
    rp_comp_barh_run = rp_comp_barh[rp_comp_barh['RP']=='R'].set_index('Package').reindex(comp_barh['Package']).reset_index()#.sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)
    rp_comp_barh_pass = rp_comp_barh[rp_comp_barh['RP']=='P'].set_index('Package').reindex(comp_barh['Package']).reset_index()#.sort_values(by='Count',ascending=True).drop(columns='Count',inplace=False)

    fig, ax = plt.subplots(1,2,figsize=(9,6))

    chart4 = rp_comp_barh_run.plot('Package',kind='barh',stacked=True,ax=ax[0],color=color_codes,xlabel='',ylabel='',legend=False)
    ax[0].set_title(downGroup + ' ' + ', '.join(distGroup) + ' Run Efficiency',fontsize=14,fontweight='bold')
    chart4.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart4 = addWhiteBarLabels(chart4,lambda v: f'{v:.0%}')

    chart5 = rp_comp_barh_pass.plot('Package',kind='barh',stacked=True,ax=ax[1],color=color_codes,xlabel='',ylabel='',legend=True)
    ax[1].set_title(downGroup + ' ' + ', '.join(distGroup) + ' Pass Efficiency',fontsize=14,fontweight='bold')
    ax[1].legend(loc='upper right',bbox_to_anchor=(1.5,1))
    chart5.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0,decimals=None))

    chart5 = addWhiteBarLabels(chart5,lambda v: f'{v:.0%}')

    plt.tight_layout()

    return chart1.get_figure(), chart2.get_figure(), chart3.get_figure(), fig

def createEfficiencybyGamePage(pdf,figFolder):
    pdf.add_page()
    
    width = 275

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+'Efficiency by Game.png',x=w/2-width/2,y=11,w=width)
    
    return pdf

def createbyDownPage(pdf,figFolder):
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+'Plays by Down.png',x=11,y=11,w=wolw)
    pdf.image(figFolder+'Eff by Down.png',x=w/2-15,y=11,w=wlw)

    return pdf

def createbyBaseDownPages(pdf,figFolder):
    # Page 1: Base Down
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+'Base Down Calls.png',x=11,y=11,h=h-22)
    pdf.image(figFolder+'Base Down Eff by Call.png',x=w/2-15,y=11,h=h-22)

    # Page 2: Base Down Efficiency
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+'Base Down Calls RP.png',x=11,y=11,h=h-22)
    pdf.image(figFolder+'Base Down Eff by Call RP.png',x=w/3+22,y=11,h=h-22)

    return pdf

def createby3rdDownPages(pdf,figFolder):
    # Page 1: 3rd Down
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+'3rd Down Calls.png',x=11,y=11,h=h-22)
    pdf.image(figFolder+'3rd Down Eff by Call.png',x=w/2-15,y=11,h=h-22)

    # Page 2: 3rd Down Efficiency RP
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+'3rd Down Calls RP.png',x=11,y=11,h=h-22)
    pdf.image(figFolder+'3rd Down Eff by Call RP.png',x=w/3+22,y=11,h=h-22)

    # Page 3: 3rd Down Efficiency Dist
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+'3rd Down Calls by Dist.png',x=11,y=11,w=w-22)
    pdf.image(figFolder+'3rd Down Eff Dist.png',x=11,y=h/2,w=w-22)

    return pdf

def createCompareStuntPages(pdf,coverPlayed,downGroup,figFolder):
    if downGroup=='Base Down':
        dn = 'BD'
    elif downGroup=='3rd Down':
        dn = '3rd Down'
    elif downGroup=='4th Down':
        dn = '4th Down'
    else:
        dn = 'Not Found'
    
    # Page 1: By Front & Stunt w/ Eff
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+dn+' '+coverPlayed+' by Front & Stunt.png',x=11,y=11,w=w/2-22,h=2*h/3-11)
    pdf.image(figFolder+dn+' '+coverPlayed+' by Front & Stunt Eff.png',x=w/2-11,y=11,w=w/2,h=2*h/3-11)

    # Page 2: by Front & Stunt RP w/ Eff
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+dn+' '+coverPlayed+' by Front & Stunt RP.png',x=11,y=11,w=w/3-5.5,h=2*h/3-16.5)
    pdf.image(figFolder+dn+' '+coverPlayed+' by Front & Stunt Eff RP.png',x=w/3+2,y=11,w=2*(w/3)-13,h=2*h/3-16.5)

    return pdf

def createComparePackagePages(pdf,downGroup,figFolder):
    if downGroup=='Base Down':
        dn = 'BD'
    elif downGroup=='3rd Down':
        dn = '3rd Down'
    elif downGroup=='4th Down':
        dn = '4th Down'
    else:
        dn = 'Not Found'
    
    # Page 1: By Front & Stunt w/ Eff
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+dn+' by Package.png',x=11,y=11,w=w/2-22,h=2*h/3-22)
    pdf.image(figFolder+dn+' by Package Eff.png',x=w/2-11,y=11,w=w/2,h=2*h/3-22)

    # Page 2: by Front & Stunt RP w/ Eff
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+dn+' by Package RP.png',x=11,y=11,w=w/3-5.5,h=2*h/3-22)
    pdf.image(figFolder+dn+' by Package Eff RP.png',x=w/3+2,y=11,w=2*(w/3)-13,h=2*h/3-22)

    return pdf

def createFieldZonePages(pdf,figFolder):
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    pdf.image(figFolder+'Field Zone.png',x=11,y=11,w=w-22)

    return pdf

def createbyRedPage(pdf,figFolder):
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.rect(10,10,w-20,h-20)

    wlw = (w/2)+2
    wolw = (w/2)-25

    pdf.image(figFolder+'Base Down Calls Red.png',x=11,y=11,w=wolw)
    pdf.image(figFolder+'Base Down Eff by Red.png',x=w/2-15,y=11,w=wlw)

    return pdf

def createWriteupPage(pdf,title):
    pdf.add_page()

    h = pdf.h
    w = pdf.w

    pdf.set_line_width(1)
    pdf.set_font('Helvetica','B',24)
    pdf.set_xy(10,10)
    pdf.cell(0,20,title,align='C')
    pdf.rect(10,10,w-20,h-20)

    return pdf

def outputPDF (pdf,teamName,year):
    pdf.output(teamName.upper()+' SCOUTING REPORT '+str(year)+'.pdf')
