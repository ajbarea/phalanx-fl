---
title: Phalanx
description: Train one model across many clients with Flower, and see what each client did in every round through OpenTelemetry traces.
hide:
  - navigation
  - toc
  - footer
---

<div class="hero" markdown>

<div class="hero-copy" markdown>

# :material-scatter-plot:{ .hero-mark aria-hidden="true" }<span class="hero-wordmark">Phalanx</span>

Train one model across many clients, and see what each one did in every round.
{ .hero-pitch }

A testbed for federated learning on [Flower](https://flower.ai/), traced with [OpenTelemetry](https://opentelemetry.io/).
{ .hero-note }

<div class="hero-buttons" markdown>

[Run it on your laptop](getting-started.md){ .md-button .md-button--primary }
[See the results](results.md){ .md-button }

</div>

</div>

<!-- figure: round-trace -->
<!-- records: 1, sha256 d09adbf2f94adb21 -->
<div class="trace" role="group" aria-labelledby="trace-title">
<span class="trace-head">
<span class="trace-title" id="trace-title">One real round, as it was traced</span>
<span class="trace-key"><span class="train">Training</span><span class="evaluate">Checking the merged model</span></span>
<span class="trace-pick" role="radiogroup" aria-labelledby="trace-show"><span class="show" id="trace-show">Show</span><input type="radio" name="trace-view" id="view-work" checked><label for="view-work">Close up</label><input type="radio" name="trace-view" id="view-checks"><label for="view-checks">Checks only</label><input type="radio" name="trace-view" id="view-all"><label for="view-all">Whole round</label></span>
</span>
<span class="trace-view" data-view="work"><span class="trace-rows">
<span class="trace-row"><span class="trace-name">Server</span><span class="trace-lane"><button type="button" class="span round cut" aria-label="The whole round, seen from the server. Time: 19.2 s. Banks that answered: 5 of 5. Sent out: 363 kB. Sent back: 182 kB. Loss on news no bank holds (lower is better): 1.058 before, 0.946 after." style="--x:0.0000;--w:1.0000;margin-left:0.000%;width:100.000%"><span class="span-time">The last 9.6 s of the round</span><span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 0</span><span class="trace-lane"><button type="button" class="span train" aria-label="Bank 0 trains on its own sentences. Time: 2.43 s. Sentences: 638. Loss (lower is better): 0.850." style="--x:0.0105;--w:0.2541;margin-left:1.045%;width:25.407%"><span class="span-time">2.43 s</span><span class="trace-facts"><span class="what">Bank 0 trains on its own sentences.</span><span>Time <b>2.43 s</b></span><span>Sentences <b>638</b></span><span>Loss (lower is better) <b>0.850</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 0 checks the merged model on sentences it kept aside. Time: 0.19 s. Sentences: 160. Loss (lower is better): 1.198." style="--x:0.8324;--w:0.0201;margin-left:56.785%;width:2.014%"><span class="trace-facts"><span class="what">Bank 0 checks the merged model on sentences it kept aside.</span><span>Time <b>0.19 s</b></span><span>Sentences <b>160</b></span><span>Loss (lower is better) <b>1.198</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 1</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 1 trains on its own sentences. Time: 1.74 s. Sentences: 488. Loss (lower is better): 1.051." style="--x:0.2681;--w:0.1823;margin-left:26.808%;width:18.233%"><span class="span-time">1.74 s</span><span class="trace-facts"><span class="what">Bank 1 trains on its own sentences.</span><span>Time <b>1.74 s</b></span><span>Sentences <b>488</b></span><span>Loss (lower is better) <b>1.051</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 1 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 122. Loss (lower is better): 1.067." style="--x:0.8541;--w:0.0170;margin-left:40.373%;width:1.697%"><span class="trace-facts"><span class="what">Bank 1 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>122</b></span><span>Loss (lower is better) <b>1.067</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 2</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 2 trains on its own sentences. Time: 0.53 s. Sentences: 175. Loss (lower is better): 0.942." style="--x:0.4525;--w:0.0554;margin-left:45.249%;width:5.544%"><span class="span-time">0.53 s</span><span class="trace-facts"><span class="what">Bank 2 trains on its own sentences.</span><span>Time <b>0.53 s</b></span><span>Sentences <b>175</b></span><span>Loss (lower is better) <b>0.942</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 2 checks the merged model on sentences it kept aside. Time: 0.11 s. Sentences: 44. Loss (lower is better): 0.675." style="--x:0.8728;--w:0.0112;margin-left:36.491%;width:1.115%"><span class="trace-facts"><span class="what">Bank 2 checks the merged model on sentences it kept aside.</span><span>Time <b>0.11 s</b></span><span>Sentences <b>44</b></span><span>Loss (lower is better) <b>0.675</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 3</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 3 trains on its own sentences. Time: 1.92 s. Sentences: 753. Loss (lower is better): 0.804." style="--x:0.5101;--w:0.2009;margin-left:51.014%;width:20.094%"><span class="span-time">1.92 s</span><span class="trace-facts"><span class="what">Bank 3 trains on its own sentences.</span><span>Time <b>1.92 s</b></span><span>Sentences <b>753</b></span><span>Loss (lower is better) <b>0.804</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 3 checks the merged model on sentences it kept aside. Time: 0.21 s. Sentences: 189. Loss (lower is better): 0.849." style="--x:0.8857;--w:0.0215;margin-left:17.459%;width:2.145%"><span class="trace-facts"><span class="what">Bank 3 checks the merged model on sentences it kept aside.</span><span>Time <b>0.21 s</b></span><span>Sentences <b>189</b></span><span>Loss (lower is better) <b>0.849</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 4</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 4 trains on its own sentences. Time: 1.04 s. Sentences: 424. Loss (lower is better): 0.777." style="--x:0.7128;--w:0.1085;margin-left:71.285%;width:10.849%"><span class="span-time">1.04 s</span><span class="trace-facts"><span class="what">Bank 4 trains on its own sentences.</span><span>Time <b>1.04 s</b></span><span>Sentences <b>424</b></span><span>Loss (lower is better) <b>0.777</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 4 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 107. Loss (lower is better): 0.669." style="--x:0.9094;--w:0.0171;margin-left:8.807%;width:1.713%"><span class="trace-facts"><span class="what">Bank 4 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>107</b></span><span>Loss (lower is better) <b>0.669</b></span></span></button></span></span>
<svg class="trace-threads" viewBox="0 0 1000 60" preserveAspectRatio="none" aria-hidden="true"><path style="--x:0.265" d="M264.5 15C542.9 15 821.3 12.5 821.3 8"></path><path style="--x:0.450" d="M450.4 25C635.9 25 821.3 17.5 821.3 8"></path><path style="--x:0.508" d="M507.9 35C664.6 35 821.3 22.5 821.3 8"></path><path style="--x:0.711" d="M711.1 45C766.2 45 821.3 27.5 821.3 8"></path><path style="--x:0.821" d="M821.3 55C821.3 55 821.3 32.5 821.3 8"></path><path class="out" style="--x:0.821" d="M821.3 8C821.3 12.5 826.9 15 832.4 15"></path><path class="out" style="--x:0.821" d="M821.3 8C821.3 17.5 837.7 25 854.1 25"></path><path class="out" style="--x:0.821" d="M821.3 8C821.3 22.5 847.1 35 872.8 35"></path><path class="out" style="--x:0.821" d="M821.3 8C821.3 27.5 853.5 45 885.7 45"></path><path class="out" style="--x:0.821" d="M821.3 8C821.3 32.5 865.4 55 909.4 55"></path></svg>
</span>
<span class="trace-axis" aria-hidden="true"><span>9.6 s</span><span>12.0 s</span><span>14.4 s</span><span>16.8 s</span><span>19.2 s</span></span>
<span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span>
</span>
<span class="trace-view" data-view="checks"><span class="trace-rows">
<span class="trace-row"><span class="trace-name">Server</span><span class="trace-lane"><button type="button" class="span round cut cut-end" aria-label="The whole round, seen from the server. Time: 19.2 s. Banks that answered: 5 of 5. Sent out: 363 kB. Sent back: 182 kB. Loss on news no bank holds (lower is better): 1.058 before, 0.946 after." style="--x:0.0000;--w:1.0000;margin-left:0.000%;width:100.000%"><span class="span-time">1.1 s of the round</span><span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 0</span><span class="trace-lane"><button type="button" class="span evaluate short" aria-label="Bank 0 checks the merged model on sentences it kept aside. Time: 0.19 s. Sentences: 160. Loss (lower is better): 1.198." style="--x:0.0908;--w:0.1751;margin-left:9.083%;width:17.506%"><span class="span-time">0.19 s</span><span class="trace-facts"><span class="what">Bank 0 checks the merged model on sentences it kept aside.</span><span>Time <b>0.19 s</b></span><span>Sentences <b>160</b></span><span>Loss (lower is better) <b>1.198</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 1</span><span class="trace-lane"><button type="button" class="span evaluate short" aria-label="Bank 1 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 122. Loss (lower is better): 1.067." style="--x:0.2800;--w:0.1475;margin-left:27.996%;width:14.747%"><span class="span-time">0.16 s</span><span class="trace-facts"><span class="what">Bank 1 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>122</b></span><span>Loss (lower is better) <b>1.067</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 2</span><span class="trace-lane"><button type="button" class="span evaluate short" aria-label="Bank 2 checks the merged model on sentences it kept aside. Time: 0.11 s. Sentences: 44. Loss (lower is better): 0.675." style="--x:0.4425;--w:0.0969;margin-left:44.251%;width:9.693%"><span class="span-time">0.11 s</span><span class="trace-facts"><span class="what">Bank 2 checks the merged model on sentences it kept aside.</span><span>Time <b>0.11 s</b></span><span>Sentences <b>44</b></span><span>Loss (lower is better) <b>0.675</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 3</span><span class="trace-lane"><button type="button" class="span evaluate short" aria-label="Bank 3 checks the merged model on sentences it kept aside. Time: 0.21 s. Sentences: 189. Loss (lower is better): 0.849." style="--x:0.5540;--w:0.1864;margin-left:55.400%;width:18.643%"><span class="span-time">0.21 s</span><span class="trace-facts"><span class="what">Bank 3 checks the merged model on sentences it kept aside.</span><span>Time <b>0.21 s</b></span><span>Sentences <b>189</b></span><span>Loss (lower is better) <b>0.849</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 4</span><span class="trace-lane"><button type="button" class="span evaluate short" aria-label="Bank 4 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 107. Loss (lower is better): 0.669." style="--x:0.7603;--w:0.1489;margin-left:76.026%;width:14.891%"><span class="span-time">0.16 s</span><span class="trace-facts"><span class="what">Bank 4 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>107</b></span><span>Loss (lower is better) <b>0.669</b></span></span></button></span></span>

</span>
<span class="trace-axis" aria-hidden="true"><span>17.49 s</span><span>17.76 s</span><span>18.04 s</span><span>18.31 s</span><span>18.59 s</span></span>
<span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span>
</span>
<span class="trace-view" data-view="all"><span class="trace-rows">
<span class="trace-row"><span class="trace-name">Server</span><span class="trace-lane"><button type="button" class="span round" aria-label="The whole round, seen from the server. Time: 19.2 s. Banks that answered: 5 of 5. Sent out: 363 kB. Sent back: 182 kB. Loss on news no bank holds (lower is better): 1.058 before, 0.946 after." style="--x:0.0000;--w:1.0000;margin-left:0.000%;width:100.000%"><span class="span-time">The whole round</span><span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 0</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 0 trains on its own sentences. Time: 2.43 s. Sentences: 638. Loss (lower is better): 0.850." style="--x:0.5067;--w:0.1267;margin-left:50.669%;width:12.666%"><span class="span-time">2.43 s</span><span class="trace-facts"><span class="what">Bank 0 trains on its own sentences.</span><span>Time <b>2.43 s</b></span><span>Sentences <b>638</b></span><span>Loss (lower is better) <b>0.850</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 0 checks the merged model on sentences it kept aside. Time: 0.19 s. Sentences: 160. Loss (lower is better): 1.198." style="--x:0.9164;--w:0.0100;margin-left:28.308%;width:1.004%"><span class="trace-facts"><span class="what">Bank 0 checks the merged model on sentences it kept aside.</span><span>Time <b>0.19 s</b></span><span>Sentences <b>160</b></span><span>Loss (lower is better) <b>1.198</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 1</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 1 trains on its own sentences. Time: 1.74 s. Sentences: 488. Loss (lower is better): 1.051." style="--x:0.6351;--w:0.0909;margin-left:63.512%;width:9.089%"><span class="span-time">1.74 s</span><span class="trace-facts"><span class="what">Bank 1 trains on its own sentences.</span><span>Time <b>1.74 s</b></span><span>Sentences <b>488</b></span><span>Loss (lower is better) <b>1.051</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 1 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 122. Loss (lower is better): 1.067." style="--x:0.9273;--w:0.0085;margin-left:20.127%;width:0.846%"><span class="trace-facts"><span class="what">Bank 1 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>122</b></span><span>Loss (lower is better) <b>1.067</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 2</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 2 trains on its own sentences. Time: 0.53 s. Sentences: 175. Loss (lower is better): 0.942." style="--x:0.7271;--w:0.0276;margin-left:72.706%;width:2.764%"><span class="trace-facts"><span class="what">Bank 2 trains on its own sentences.</span><span>Time <b>0.53 s</b></span><span>Sentences <b>175</b></span><span>Loss (lower is better) <b>0.942</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 2 checks the merged model on sentences it kept aside. Time: 0.11 s. Sentences: 44. Loss (lower is better): 0.675." style="--x:0.9366;--w:0.0056;margin-left:18.192%;width:0.556%"><span class="trace-facts"><span class="what">Bank 2 checks the merged model on sentences it kept aside.</span><span>Time <b>0.11 s</b></span><span>Sentences <b>44</b></span><span>Loss (lower is better) <b>0.675</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 3</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 3 trains on its own sentences. Time: 1.92 s. Sentences: 753. Loss (lower is better): 0.804." style="--x:0.7558;--w:0.1002;margin-left:75.579%;width:10.017%"><span class="span-time">1.92 s</span><span class="trace-facts"><span class="what">Bank 3 trains on its own sentences.</span><span>Time <b>1.92 s</b></span><span>Sentences <b>753</b></span><span>Loss (lower is better) <b>0.804</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 3 checks the merged model on sentences it kept aside. Time: 0.21 s. Sentences: 189. Loss (lower is better): 0.849." style="--x:0.9430;--w:0.0107;margin-left:8.704%;width:1.069%"><span class="trace-facts"><span class="what">Bank 3 checks the merged model on sentences it kept aside.</span><span>Time <b>0.21 s</b></span><span>Sentences <b>189</b></span><span>Loss (lower is better) <b>0.849</b></span></span></button></span></span>
<span class="trace-row"><span class="trace-name">Bank 4</span><span class="trace-lane"><button type="button" class="span train short" aria-label="Bank 4 trains on its own sentences. Time: 1.04 s. Sentences: 424. Loss (lower is better): 0.777." style="--x:0.8568;--w:0.0541;margin-left:85.685%;width:5.408%"><span class="trace-facts"><span class="what">Bank 4 trains on its own sentences.</span><span>Time <b>1.04 s</b></span><span>Sentences <b>424</b></span><span>Loss (lower is better) <b>0.777</b></span></span></button><button type="button" class="span evaluate short" aria-label="Bank 4 checks the merged model on sentences it kept aside. Time: 0.16 s. Sentences: 107. Loss (lower is better): 0.669." style="--x:0.9548;--w:0.0085;margin-left:4.390%;width:0.854%"><span class="trace-facts"><span class="what">Bank 4 checks the merged model on sentences it kept aside.</span><span>Time <b>0.16 s</b></span><span>Sentences <b>107</b></span><span>Loss (lower is better) <b>0.669</b></span></span></button></span></span>
<svg class="trace-threads" viewBox="0 0 1000 60" preserveAspectRatio="none" aria-hidden="true"><path style="--x:0.633" d="M633.4 15C772.1 15 910.9 12.5 910.9 8"></path><path style="--x:0.726" d="M726.0 25C818.5 25 910.9 17.5 910.9 8"></path><path style="--x:0.755" d="M754.7 35C832.8 35 910.9 22.5 910.9 8"></path><path style="--x:0.856" d="M856.0 45C883.4 45 910.9 27.5 910.9 8"></path><path style="--x:0.911" d="M910.9 55C910.9 55 910.9 32.5 910.9 8"></path><path class="out" style="--x:0.911" d="M910.9 8C910.9 12.5 913.7 15 916.4 15"></path><path class="out" style="--x:0.911" d="M910.9 8C910.9 17.5 919.1 25 927.3 25"></path><path class="out" style="--x:0.911" d="M910.9 8C910.9 22.5 923.8 35 936.6 35"></path><path class="out" style="--x:0.911" d="M910.9 8C910.9 27.5 927.0 45 943.0 45"></path><path class="out" style="--x:0.911" d="M910.9 8C910.9 32.5 932.9 55 954.8 55"></path></svg><span class="trace-note" style="--w:0.5067"><span>Probably the simulation starting its worker process</span></span>
</span>
<span class="trace-axis" aria-hidden="true"><span>0.0 s</span><span>4.8 s</span><span>9.6 s</span><span>14.4 s</span><span>19.2 s</span></span>
<span class="trace-facts"><span class="what">The whole round, seen from the server.</span><span>Time <b>19.2 s</b></span><span>Banks that answered <b>5 of 5</b></span><span>Sent out <b>363 kB</b></span><span>Sent back <b>182 kB</b></span><span>Loss on news no bank holds (lower is better) <b>1.058 before, 0.946 after</b></span></span>
</span>
<span class="trace-source">Five simulated banks learn to read financial news, one at a time, on the processor of one PC. Recorded 2 January 2027 at commit 9bd4db11d. Point at a bar, or tap it. <a href="results/#the-traced-round">What was run</a></span>
</div>
<!-- /figure -->

</div>

<section class="landing-section" markdown>

## The data stays home. The model travels.

Federated learning trains one shared model without gathering the data in one place. Phalanx runs that loop on your own machine, with simulated clients, and records each step as it happens.
{ .section-lead }

<ol class="round-steps">
<li class="is-server"><strong>Send</strong> The server sends the current adapters to the clients. Adapters are the small trained part of the model.</li>
<li><strong>Train</strong> Each client trains them on its own data. Those are the teal bars above, where the clients are banks.</li>
<li class="is-server"><strong>Merge</strong> The server averages what comes back. A client with more data counts for more.</li>
<li class="is-check"><strong>Check</strong> Clients test the merged model on data they kept aside, the violet bars. Then the server tests it on data no client has.</li>
</ol>

</section>

<section class="landing-section landing-section--alt" markdown>

<div class="section-split" markdown>

<div markdown>

## One bank lies. Which merging rules hold?

Twelve simulated banks train one model to read financial news. One of them marks all its bad news as good, and sends its update twelve times too strong.
{ .section-lead }

With a plain average, the shared model starts to call most bad news good. The five robust rules keep that share within about four points of normal.
{ .section-lead }

[Read what was run, and what it does not show](results.md)
{ .section-go }

</div>

<!-- figure: poisoning -->
<!-- records: 54, sha256 a15164a6104fde77 -->
<figure class="ranges">
<span class="ranges-title">Bad news the shared model calls good news</span>
<span class="ranges-key"><span class="a">All 12 banks honest</span><span class="b">One bank lies and shouts</span></span>
<span class="ranges-row" role="img" aria-label="Plain average: 8.7% with no liar, 58.4% with one (lowest 55.6%, highest 63.9%)"><span class="ranges-name">Plain average</span><span class="ranges-lane"><i class="a" style="left:10.07%;width:1.33%;--m:65.0%"></i><i class="b" style="left:69.47%;width:10.47%;--m:33.8%"></i><b style="left:79.93%">58%</b></span></span>
<span class="ranges-row" role="img" aria-label="Trimmed mean: 8.3% with no liar, 12.3% with one (lowest 12.3%, highest 12.7%)"><span class="ranges-name">Trimmed mean</span><span class="ranges-lane"><i class="a" style="left:9.73%;width:1.07%;--m:62.5%"></i><i class="b" style="left:15.33%;width:0.53%;--m:12.5%"></i><b style="left:15.87%">12%</b></span></span>
<span class="ranges-row" role="img" aria-label="Median: 8.4% with no liar, 10.8% with one (lowest 10.7%, highest 11.2%)"><span class="ranges-name">Median</span><span class="ranges-lane"><i class="a" style="left:9.47%;width:1.20%;--m:88.9%"></i><i class="b" style="left:13.40%;width:0.60%;--m:22.2%"></i><b style="left:14.00%">11%</b></span></span>
<span class="ranges-row" role="img" aria-label="Krum: 11.2% with no liar, 10.2% with one (lowest 10.0%, highest 12.3%)"><span class="ranges-name">Krum</span><span class="ranges-lane"><i class="a" style="left:12.47%;width:4.07%;--m:37.7%"></i><i class="b" style="left:12.47%;width:2.87%;--m:11.6%"></i><b style="left:16.53%">10%</b></span></span>
<span class="ranges-row" role="img" aria-label="Multi-Krum: 9.2% with no liar, 9.0% with one (lowest 8.4%, highest 9.5%)"><span class="ranges-name">Multi-Krum</span><span class="ranges-lane"><i class="a" style="left:11.40%;width:0.13%;--m:100.0%"></i><i class="b" style="left:10.53%;width:1.33%;--m:55.0%"></i><b style="left:11.87%">9%</b></span></span>
<span class="ranges-row" role="img" aria-label="Bulyan: 8.5% with no liar, 8.6% with one (lowest 7.6%, highest 8.8%)"><span class="ranges-name">Bulyan</span><span class="ranges-lane"><i class="a" style="left:10.53%;width:0.27%;--m:25.0%"></i><i class="b" style="left:9.47%;width:1.53%;--m:87.0%"></i><b style="left:11.00%">9%</b></span></span>
<span class="ranges-axis" aria-hidden="true"><span style="left:0.00%">0%</span><span style="left:25.00%">20%</span><span style="left:50.00%">40%</span><span style="left:75.00%">60%</span><span style="left:100.00%">80%</span></span>
<span class="ranges-note">Share of truly negative sentences labelled positive, averaged over rounds 6 to 20, while the bank attacks. Dot: median of 3 seeds. Bar: lowest to highest. The printed number is the median with the liar.</span>
</figure>
<!-- /figure -->

</div>

</section>

<section class="landing-section" markdown>

<div class="section-split" markdown>

<div markdown>

## Watch your own run

No GPU and no account needed. Print the trace in the terminal, or open it in Jaeger, a free viewer that runs on your machine.
{ .section-lead }

[Start with a smaller run, or with Jaeger](getting-started.md)
{ .section-go }

</div>

```bash
git clone https://github.com/ajbarea/phalanx-fl.git && cd phalanx-fl
make sync      # install
make trace     # train, and print every span
```

</div>

<div class="next-grid" markdown>

<a class="next-card" href="getting-started/" markdown>:lucide-play: **Get started** Install it, run it, and send the trace to Jaeger.</a>
<a class="next-card" href="results/" markdown>:lucide-chart-no-axes-column: **Results** What was run, what came out, and what it does not show.</a>
<a class="next-card" href="telemetry/" markdown>:lucide-activity: **Telemetry** Every span, attribute and metric, and how failures look.</a>
<a class="next-card" href="configuration/" markdown>:lucide-sliders-horizontal: **Settings** Model, data, merging rule, attackers and rounds.</a>

</div>

</section>

<footer class="landing-footer">
  <span>2026 <img src="assets/brand.png" alt="" aria-hidden="true" width="12" height="20" class="brand-mark"> AJ Barea</span>
  <a href="https://github.com/ajbarea/phalanx-fl" aria-label="Phalanx-FL on GitHub">
    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>
  </a>
</footer>
