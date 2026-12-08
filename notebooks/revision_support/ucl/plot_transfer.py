"""Render the revision figure from the two published companion result files."""
from pathlib import Path
import json
import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('results_directory', type=Path)
parser.add_argument('figure', type=Path)
args = parser.parse_args()
results = json.loads((args.results_directory / 'results.json').read_text())['specifications']
diag = json.loads((args.results_directory / 'diagnostic_intervals.json').read_text())
base=results['primary_native_retained_log']
rows=[('Primary comparisons',[
 ('Early–late difference alone',base['endpoint']['gain'],base['endpoint']['ci95']),
 ('Best linear one-dimensional model',base['rank1']['gain'],base['rank1']['ci95']),
 ('Single dimension with one bend',base['bend']['gain'],base['bend']['ci95'])]),
 ('Exact word positions, relative to the best linear one-dimensional model',[
 (label,results[key]['rank1']['gain'],diag[key]['rank1'])
 for label,key in [('Unadjusted','primary_native_exact_log'),('Lexical and positional adjustment','primary_native_adjusted_log')]])]
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'font.size':9.4})
fig,axes=plt.subplots(2,1,figsize=(7.35,3.5),sharex=True,gridspec_kw={'height_ratios':[3,2]})
fig.subplots_adjust(left=.36,right=.97,top=.89,bottom=.16,hspace=.69)
for ax,(heading,items) in zip(axes,rows):
    ax.text(-.55,1.1,heading,transform=ax.transAxes,weight='bold',size=9)
    ax.axvline(0,color='0.43',lw=.9)
    for i,(label,v,(lo,hi)) in enumerate(items):
        c='#145779' if label!='Lexical and positional adjustment' else '#8c4d17'
        ax.errorbar(v*100,i,xerr=[[100*(v-lo)],[100*(hi-v)]],fmt='o',color=c,capsize=3,lw=1.6,ms=5)
        ax.text(hi*100+1,i,f'{v*100:.1f}%',va='center',fontsize=8.5,color=c)
    ax.set_yticks(range(len(items)),[r[0] for r in items])
    ax.set_ylim(len(items)-.52,-.5);ax.set_xlim(-7,44)
    ax.xaxis.set_major_locator(MultipleLocator(10));ax.grid(axis='x',color='0.9',lw=.5)
    ax.set_axisbelow(True);ax.tick_params(axis='both',length=0)
    for spine in ax.spines.values():spine.set_visible(False)
axes[-1].set_xlabel('Reduction in held-out squared error (%)',labelpad=6)
fig.savefig(args.figure, dpi=120)
