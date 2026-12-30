# Published models

Twelve models from the literature, in BNGL, from [BNGL-Models](https://github.com/wshlavacek/BNGL-Models), the collection curated by Bill Hlavacek ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The files are unchanged ([`LICENSE`](LICENSE) names the commit). Each one cites its paper, explains its parameters and rules in comments, and ends with the simulations it was written for.

They were chosen because bngsim runs each file's own actions as written, in about a second (one takes half a minute), and because each shows something different. Every ODE run agrees with the output of BNG2.pl that BNGL-Models keeps as its reference.

| Model | Shows | Its actions | Paper |
|---|---|---|---|
| [`genetic_switch_gardner2000`](genetic_switch_gardner2000.bngl) | two genes that repress each other: a pulse of inducer flips the switch and it stays flipped; a scan finds where bistability ends | ode, scan ode | Gardner, Cantor & Collins (2000) Nature 403:339 [doi](https://doi.org/10.1038/35002131) |
| [`lac_operon_dreisigmeyer2008`](lac_operon_dreisigmeyer2008.bngl) | induction of the lac operon by lactose, and a scan of external lactose | ode, scan ode | Dreisigmeyer et al. (2008) IET Syst Biol 2:293 [doi](https://doi.org/10.1049/iet-syb:20080095) |
| [`kinetic_proofreading_hlavacek2001`](kinetic_proofreading_hlavacek2001.bngl) | a receptor dimer must survive a chain of modifications to signal: a scan of the ligand's off rate shows the discrimination | ode, scan ode | Hlavacek, Redondo, Wofsy & Goldstein (2002) Bull Math Biol 64:887 [doi](https://doi.org/10.1006/bulm.2002.0306) |
| [`combinatorial_egfr_signaling_blinov2006_pathway`](combinatorial_egfr_signaling_blinov2006_pathway.bngl) | early EGFR signaling written species by species (18 species), as Kholodenko et al. (1999) drew it | ode | Blinov, Faeder, Goldstein & Hlavacek (2006) BioSystems 83:136 [doi](https://doi.org/10.1016/j.biosystems.2005.06.014) |
| [`combinatorial_egfr_signaling_blinov2006`](combinatorial_egfr_signaling_blinov2006.bngl) | the same signaling written as rules: 356 species and 3749 reactions from a page of BNGL (about half a minute) | ode | Blinov, Faeder, Goldstein & Hlavacek (2006) BioSystems 83:136 [doi](https://doi.org/10.1016/j.biosystems.2005.06.014) |
| [`mapk_relaxation_oscillations_kochanczyk2017`](mapk_relaxation_oscillations_kochanczyk2017.bngl) | pulses of ERK activity from feedbacks in the MAPK cascade, over a day | ode | Kochańczyk et al. (2017) Sci Rep 7:38244 [doi](https://doi.org/10.1038/srep38244) |
| [`extrinsic_apoptosis_lopez2013`](extrinsic_apoptosis_lopez2013.bngl) | EARM 2.0: a long delay, then cell death all at once (74 species) | ode | Lopez, Muhlich, Bachman & Sorger (2013) Mol Syst Biol 9:646 [doi](https://doi.org/10.1038/msb.2013.1) |
| [`four_flux_network_isotopomer_labeling_mu2010`](four_flux_network_isotopomer_labeling_mu2010.bngl) | 13C labeling through a small metabolic network, the atoms tracked by BNGL components; four runs with pool sizes and fluxes changed | ode | Mu, Bauer, Faeder & Hlavacek (2010) Handbook of Chemoinformatics Algorithms, pp. 399-422 |
| [`covid19_regional_epidemic_forecasting_lin2021`](covid19_regional_epidemic_forecasting_lin2021.bngl) | not molecules but people: an epidemic model with social distancing, with its fit for New York City | ode | Lin et al. (2021) Emerg Infect Dis 27:767 [doi](https://doi.org/10.3201/eid2703.203364) |
| [`noise_resistant_circadian_oscillator_vilar2002`](noise_resistant_circadian_oscillator_vilar2002.bngl) | an activator-repressor clock, as ODEs and as one stochastic history | ode, ssa | Vilar, Kueh, Barkai & Leibler (2002) PNAS 99:5988 [doi](https://doi.org/10.1073/pnas.092133899) |
| [`demographic_noise_predator_prey_cycles_mckane2005`](demographic_noise_predator_prey_cycles_mckane2005.bngl) | predator and prey cycles that chance alone sustains: the stochastic run keeps cycling where the ODEs would settle | ssa | McKane & Newman (2005) Phys Rev Lett 94:218102 [doi](https://doi.org/10.1103/PhysRevLett.94.218102) |
| [`three_stage_stochastic_gene_expression_shahrezaei2008`](three_stage_stochastic_gene_expression_shahrezaei2008.bngl) | a gene switching on and off, mRNA, protein: bursts of expression in a long stochastic run | ssa | Shahrezaei & Swain (2008) PNAS 105:17256 [doi](https://doi.org/10.1073/pnas.0803850105) |

## Run them

In JupyterLab, open [`models.ipynb`](models.ipynb): it runs and plots five of them, checks the ten with an ODE run against their reference values, and has a `show` function for any of the twelve.

Without Jupyter, [`run.py`](run.py) runs every model's actions and makes the same check (exit 1 where a model differs):

```bash
docker run --rm montanamendy/bngsim python /examples/models/run.py
docker run --rm montanamendy/bngsim python /examples/models/run.py genetic_switch_gardner2000
```

In your own script:

```python
import bngsim

out = bngsim.run_bngl("/examples/models/genetic_switch_gardner2000.bngl")   # the file's own actions
out.runs[0].result.observables["Obs_Tot_R1"]

model = bngsim.Model.load("/examples/models/genetic_switch_gardner2000.bngl")   # or your own run
result = bngsim.Simulator(model, method="ode").run(t_span=(0, 20), n_points=201)
```

## What was left out

BNGL-Models has 65 model folders. Its network-free models (NFsim) are not here: they take minutes to hours, and need each model's BioNetGen XML. Neither are models whose networks take minutes to generate, files that need a BioNetGen newer than the image's 2.9.3, or models that carry a third party's license terms. Most of the others run in bngsim too: copy any `.bngl` file from the collection into your folder and call `bngsim.run_bngl` on it.

`models.json` is the list this folder's notebook, script and tests read: each file's title, paper, path in BNGL-Models, and the reference values its ODE run is checked against.
