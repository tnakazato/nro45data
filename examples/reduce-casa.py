import glob
import os
import shutil
import numpy as np

from casatools import table
from casatasks import concat, listobs, mstransform, sdbaseline
from casaplotms import plotms

psw2_list = sorted(glob.glob("psw2.2511*.ms"))
output_ms = "concatenated.ms"

for infile in psw2_list:
    tb = table()
    tb.open(infile, nomodify=False)
    try:
        nrows = tb.nrows()
        for i in range(nrows):
            # spectra and flag are 2-D array with shape (npol, nchan)
            # where npol is number of polarizations which is 2 (XX and YY) for your data
            # and nchan is number of spectral channels
            spectra = tb.getcell("FLOAT_DATA", i)
            flag = tb.getcell("FLAG", i)

            # generate masked array
            ma = np.ma.masked_array(spectra, flag)

            # take stddev along spectral axis
            rms = np.ma.std(ma, axis=1)

            # then set weight to MS
            weight = 1 / (rms * rms)
            tb.putcell("WEIGHT", i, weight)
    finally:
        tb.close()
concat(vis=psw2_list, concatvis=output_ms)
tb.open(output_ms, nomodify=False)
antenna_id = np.zeros(tb.nrows(), dtype=int)
tb.putcol("OBSERVATION_ID", antenna_id)
tb.close()

avgfile = output_ms + "_avg"
blfile = output_ms + "_bl"

# delete existing MS as mstransform doesn't have overwrite parameter
if os.path.exists(avgfile):
    shutil.rmtree(avgfile)

# summarize data
listobs(vis=output_ms, listfile=infile + ".listobs.txt", verbose=True, overwrite=True)

# time averaging
mstransform(
    vis=output_ms, outputvis=avgfile, timeaverage=True, datacolumn="float_data", timebin="1e11", timespan="scan"
)

# baseline subtraction: 1st order polynomial
sdbaseline(
    infile=avgfile,
    datacolumn="float_data",
    intent="OBSERVE_TARGET#ON_SOURCE*",
    blfunc="poly",
    order=1,
    outfile=blfile,
    overwrite=True,
)

# plot result
plotms(
    vis=blfile,
    xaxis="frequency",
    yaxis="amp",
    ydatacolumn="float",
    averagedata=False,
    coloraxis="corr",
    showlegend=True,
    iteraxis="spw",
    gridrows=4,
    gridcols=2,
    width=756,
    height=1024,
    title=infile,
    showgui=False,
    plotfile=blfile + ".amp_vs_freq.png",
    overwrite=True,
)
