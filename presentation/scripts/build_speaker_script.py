# /// script
# requires-python = ">=3.11"
# dependencies = ["reportlab==4.2.5", "pypdfium2==4.30.0"]
# ///
"""Speaker script for the SEE deck: per-slide speech, figure-reading guides and likely questions.

Reads the Keynote-exported deck preview for thumbnails and the saved result JSON for every number.
"""
from pathlib import Path
from io import BytesIO
import json
import sys
import pypdfium2 as pdfium
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether

ROOT = Path(__file__).resolve().parents[2]
DECK_PDF = ROOT / 'presentation/concrete-strength-de-svr-presentation.pdf'
OUT = ROOT / 'presentation/concrete-strength-de-svr-speaker-script.pdf'

# Arial covers γ, ε, ≈, −, → and ²; the paths are the macOS and Windows system locations.
FONT_DIRS = {'darwin': Path('/System/Library/Fonts/Supplemental'), 'win32': Path('C:/Windows/Fonts')}
FILES = {'darwin': ('Arial.ttf', 'Arial Bold.ttf', 'Arial Italic.ttf'), 'win32': ('arial.ttf', 'arialbd.ttf', 'ariali.ttf')}
for name, f in zip(('Arial', 'Arial-Bold', 'Arial-Italic'), FILES[sys.platform]):
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIRS[sys.platform] / f)))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial-Italic', boldItalic='Arial-Bold')

NAVY = colors.HexColor('#00236E')
TINT = colors.HexColor('#DDEEF5')
NOTE = colors.HexColor('#FFF6E0')
base = ParagraphStyle('base', fontName='Arial', fontSize=10.5, leading=15, spaceAfter=6)
H = ParagraphStyle('h', base, fontName='Arial-Bold', fontSize=15, leading=19, textColor=NAVY, spaceAfter=2)
SUB = ParagraphStyle('sub', base, fontSize=9, textColor=colors.grey, spaceAfter=8)
LABEL = ParagraphStyle('label', base, fontName='Arial-Bold', fontSize=10.5, textColor=NAVY, spaceBefore=4, spaceAfter=3)
SAY = ParagraphStyle('say', base, leftIndent=8)
BOXT = ParagraphStyle('boxt', base, fontSize=10, leading=14, spaceAfter=4)
TITLE = ParagraphStyle('title', base, fontName='Arial-Bold', fontSize=22, leading=28, textColor=NAVY, spaceAfter=10)

# Evidence: every number below comes from these saved files.
final = json.loads((ROOT / 'results/final/final_results.json').read_text())['comparison']
ext = json.loads((ROOT / 'results/extension/extension_results.json').read_text())
agg = {(a['feature_set'], a['method']): a for a in ext['aggregates']}
ard = {(a['space'], a['method']): a for a in json.loads((ROOT / 'results/extension2/ard_results.json').read_text())['aggregates']}
rep = json.loads((ROOT / 'results/extension2/replication_results.json').read_text())
dflt = final['default_svr']['holdout']; rs = final['random_search']['holdout']; de = final['de']['holdout']
de_o, rs_o, def_o = de['rmse']['mean'], rs['rmse']['mean'], dflt['rmse']
de_n = agg['log_age', 'rand/1/bin']['holdout_rmse']['mean']; rs_n = agg['log_age', 'RandomSearch']['holdout_rmse']['mean']
def_n = ext['default_svr']['log_age']['holdout_metrics']['rmse']
tune = 100 * (1 - de_o / def_o); logg = 100 * (de_o - de_n) / de_o
gap = rep['summary']['all_splits_holdout']; nsplit = rep['summary']['splits_total']
de_hold_better = rep['summary']['splits_de_better_holdout']
de_val_better = sum(x['d_validation'] > 0 for x in rep['per_split']) + (rep['original_split']['d_validation'] > 0)
worst = min(rep['per_split'], key=lambda x: x['d_holdout'])
v = lambda sp, m, k='validation_rmse': ard[sp, m][k]['mean']
r2 = lambda fs, m: agg[fs, m]['holdout_r2']['mean']
L10 = 'log<sub>10</sub>'

# (title, section, speech paragraphs, figure guide or None, likely questions)
SLIDES = [
('Title slide', 'Opening',
 ['Good morning. We are R V Abhishek, Sushanth S, Ullas N and Vedantha V V, guided by Prof. Manoj Kumar.',
  'Our project is <b>Concrete Compressive Strength Prediction using Differential Evolution–optimized Support Vector Regression</b>. In one line: we predict how strong a concrete mix will be, and we use Differential Evolution, a bio-inspired optimizer, to tune the prediction model.',
  'We will go through four parts: the background of the problem, why we chose DE, three experiments with their results, and our conclusions.'],
 None, []),
('Table of Contents', 'Opening',
 ['The talk has four sections. Section 1 sets up the problem, the dataset and what others have already done. Section 2 explains why Differential Evolution suits this problem. Section 3 is the core: three experiments, each with its own results. Section 4 summarises what we learned.'],
 None, []),
('Problem Statement', 'Section 1: Background',
 ['Concrete strength is normally measured by casting a specimen, curing it for days, often 28, and then crushing it. That is slow and it destroys the sample. A model that predicts strength from the mix recipe and age gives an early estimate.',
  'We use <b>Support Vector Regression with an RBF kernel</b>. SVR works well on small tabular datasets, but only when three hyperparameters are set well: <b>C</b>, the penalty on errors; <b>γ</b>, how local the kernel is; and <b>ε</b>, the width of the tube inside which errors are ignored.',
  'Our question is: can Differential Evolution tune C, γ and ε better than the default settings, and better than an equally budgeted Random Search? We keep the data splits, preprocessing, bounds and budgets identical so the comparison is fair.'],
 None,
 [('Why SVR and not a neural network?', 'With about 1,000 rows, SVR is data-efficient and has only three hyperparameters to tune, which keeps the optimizer comparison clean. Our goal is to study the tuner, not to find the best possible learner.'),
  ('What does ε do?', 'Errors smaller than ε cost nothing; only points outside the ε-tube become support vectors. Larger ε gives a simpler, flatter model.')]),
('Introduction to Optimization Problems', 'Section 1: Background',
 [f'We frame tuning as an optimization problem. The decision variables are {L10} C, {L10} γ and {L10} ε. The objective is to minimise the five-fold cross-validation RMSE on the development data. The constraints are box bounds on each variable and a fixed budget of 300 objective calls.',
  'Two properties matter. First, this is a <b>black box</b>: to score one candidate we train five SVR models, and there is no formula for the gradient. Second, each call is <b>expensive</b>. So we need a method that needs only fitness values and uses its calls wisely.',
  'The holdout set is never used during tuning; it only scores the final, frozen choices.'],
 None,
 [('Why search on a log scale?', f'C ranges from 0.01 to 10,000. On a log scale each order of magnitude gets equal attention; on a linear scale almost all samples would land in the largest decade.'),
  ('Why 300 calls?', 'It was fixed in the protocol before the final runs, from pilot timing: 300 calls means 1,500 SVR fits per run, and both methods get exactly the same count, including initialization.')]),
('Dataset and Preprocessing', 'Section 1: Background',
 ['The data is the <b>UCI Concrete Compressive Strength</b> dataset donated by I-Cheng Yeh. It has 1,030 rows, no missing values, seven ingredient quantities in kg per cubic metre plus age in days, and the target is strength in MPa.',
  'One detail matters a lot: only 996 input combinations are unique. If we split rows randomly, an identical mix could appear in both training and test, which leaks information. So we group identical mixes and split by group: 826 development rows and 204 holdout rows, and five group-disjoint cross-validation folds inside development.',
  'The scaler is fitted inside each fold, so no statistics from validation data leak into training.'],
 None,
 [('Why group the duplicates?', 'Identical inputs on both sides of a split make the test look easier than it is. Grouping gives a more honest estimate.'),
  ('Why a fixed holdout instead of only CV?', 'CV drives the search; the holdout is a separate final check on choices that are already frozen.')]),
('Existing Solutions on This Dataset', 'Section 1: Background',
 ['This dataset has a long history. Yeh introduced it in 1998 using artificial neural networks. Cheng and colleagues in 2012 combined fuzzy logic with a weighted SVM and tuned it with a genetic algorithm, so evolutionary tuning of SVMs has been tried before. Erdal in 2013 used ensembles of decision trees, Chou and colleagues in 2014 benchmarked several machine-learning models, and Feng and colleagues in 2020 used AdaBoost and reported an average R² above 0.95 under 10-fold cross-validation.',
  'Two points. First, the <b>gap</b>: earlier work does not test whether the evolutionary tuner actually beats a simple Random Search with the same budget. That is what we check. Second, a <b>caution</b>: published scores come from different splits and protocols, so we do not compare our numbers with theirs directly.'],
 {'what': 'A table of five published studies: who, which method, and what the abstract reports.',
  'how': 'Read it left to right per row. Point out that row 2 (Cheng et al.) is the closest to our work: a GA tuning an SVM. Then move to the two bullets below the table.',
  'stress': 'We only quote what we verified from the abstracts; only Feng et al. has a number on the slide.'},
 [('Feng et al. got R² above 0.95; you got about 0.90. Is your model worse?', f'Not comparable: they used row-wise 10-fold CV with a boosted ensemble; we use a group-disjoint holdout with a single SVR (our DE R² is {r2("log_age","rand/1/bin"):.3f} with ln(age)). Our goal is a fair optimizer comparison, not a leaderboard score.')]),
('What are Nature-Inspired Algorithms?', 'Section 2: Why DE',
 ['Nature-inspired algorithms copy strategies from biology, groups of animals or physical processes. They all share a loop: keep a population of candidate solutions, measure each one with a fitness function, create new candidates by variation, and keep the better ones.',
  'A Genetic Algorithm uses selection, crossover and mutation. Differential Evolution creates new candidates from the <i>differences</i> between population members. Particle Swarm moves particles using their own best and the swarm\'s best positions.',
  'The common advantage is that no gradient is needed. The caveat is that performance depends on the task and on the control settings, so we must test, not assume.'],
 None, []),
('Classification of Nature-Inspired Algorithms', 'Section 2: Why DE',
 ['We can group these methods into three families. <b>Evolutionary</b>: GA and DE. <b>Swarm intelligence</b>: PSO and Ant Colony Optimization. <b>Physical processes</b>: Simulated Annealing.',
  'We implemented DE, specifically DE/rand/1/bin, and two variants for an ablation: current-to-best/1 and the self-adaptive jDE. Our comparator is Random Search with the same budget. The other algorithms are background only; we did not run them.'],
 None,
 [('What does DE/rand/1/bin mean?', 'rand: the base vector is random; 1: one difference vector; bin: binomial crossover.')]),
('Why Differential Evolution for This Problem?', 'Section 2: Why DE',
 ['This slide is the core of our choice. Read it row by row: what our problem needs, how DE meets it, and what a typical alternative would require.',
  f'One: our variables, {L10} C, γ and ε, are continuous real numbers. DE works on real vectors directly; a classic GA encodes genes as bits or discrete values. Two: the objective is a black box with no gradient; DE only needs fitness values, as the Medium article on DE also points out. Three: the variables differ in sensitivity; DE\'s step is F times the difference of two population members, so it automatically shrinks as the population converges. GA mutation sizes or PSO velocity limits must be set by hand. Four: each call is expensive; DE has only three controls, population size, F and CR, and greedy one-to-one selection never loses a good solution. Five: as Experiment 1 shows, the error surface has one broad good region, and the article notes DE suits problems with one or few minima and converges faster than conventional evolutionary algorithms.',
  'We also took the article\'s caveats seriously: DE can need many evaluations and need not find the global optimum. That is why every method gets exactly 300 calls and we always compare against Random Search.'],
 {'what': 'A three-column comparison table, not a chart.',
  'how': 'Go row by row, left to right. Spend most time on rows 3 and 4 (self-scaling step, few controls): these are DE\'s real distinguishing features.',
  'stress': 'We are not claiming DE beats GA or PSO; we did not run them. We are explaining why DE is a natural fit.'},
 [('Why not PSO?', 'PSO is a reasonable alternative. DE has fewer controls, works natively on real vectors and its step size adapts automatically. We did not run PSO, so we make no claim that DE is better; an equal-budget PSO comparison is in our future scope.'),
  ('Real-coded GAs exist. Isn\'t row 1 unfair?', 'Yes, real-coded GAs exist; the row says "classic GA". The stronger reasons for DE are the self-scaling step and the small number of controls.'),
  ('How do you know your DE implementation is correct?', 'It has unit tests for every operator (57 tests pass in total), and in Stage 2 it beat Random Search on the Sphere and Rastrigin test functions with the same 300-call budget.')]),
('Differential Evolution: Explicit Operators', 'Section 2: Why DE',
 ['Here is DE/rand/1/bin exactly as we coded it. We start with 15 random candidates inside the bounds. For each target, we pick three other distinct members, r1, r2 and r3. The <b>mutant</b> is x<sub>r1</sub> plus 0.8 times (x<sub>r2</sub> minus x<sub>r3</sub>), clipped to the bounds.',
  '<b>Crossover</b> mixes the mutant and the target: each coordinate comes from the mutant with probability 0.9, and one coordinate is always forced from the mutant so the trial is never just a copy. We evaluate the trial and keep it only if it is no worse than the target. Updates are applied at the end of each generation. We stop after exactly 300 calls, with no hidden extra polishing.'],
 None,
 [('Why F = 0.8 and CR = 0.9?', 'They are standard settings in the range Storn and Price recommend, fixed before the final runs. Our variant ablation in Experiment 2, including self-adaptive jDE, showed the result is not sensitive to them here.'),
  ('Why population 15?', 'Five times the number of dimensions (3), a common rule of thumb; it also divides the 300-call budget exactly: 15 + 19 × 15.')]),
('DE Flowchart (as Implemented)', 'Section 2: Why DE',
 ['The flowchart shows the same steps as a loop. Start top left: initialize and evaluate 15 candidates, that is calls 1 to 15. Then for each target: draw donors, mutate, cross over, evaluate, and replace the target if the trial is no worse. When all 15 targets are done, that is one generation. After 19 generations we have used exactly 300 calls and return the best candidate found.'],
 {'what': 'The DE loop as boxes and decision diamonds.',
  'how': 'Trace it with your pointer: top row left to right (initialize, evaluate, donors, mutate, crossover), down to evaluate trial, then the three diamonds right to left (trial no worse?, all targets done?, budget used?).',
  'stress': 'The cards below give the budget arithmetic: 15 + 19 × 15 = 300.'},
 []),
('System Architecture: Data to Evidence', 'Section 3: Experiments',
 ['This is the pipeline shared by all three experiments. Stage 1, data: audit the raw file, keep all rows, group the duplicates. Stage 2, splits and features: one group holdout split, five CV folds, and the feature representation. Stage 3, optimisation on development data only: the tuner proposes C, γ, ε; the evaluator returns the mean CV RMSE; we freeze the best candidate per method and seed. Stage 4: refit once on all development rows and score the 204-row holdout once.',
  'Experiment 2 changes only the features box; Experiment 3 changes only the search space and the splits. Everything else stays fixed, so differences come from what we changed.'],
 {'what': 'A four-stage flow diagram; colour marks the stage (blue data, teal splits, orange optimization, green evaluation).',
  'how': 'Read row by row, top to bottom. Point to the two-way arrows in row 3: that is the optimization loop between tuner and evaluator.',
  'stress': '"Holdout never consulted" during optimization, and scored once at the end.'},
 []),
('Implementation and Results', 'Section 3: Experiments',
 [f'One pipeline, three experiments. Experiment 1 uses the raw features and compares default SVR, Random Search and DE. Experiment 2 replaces age with its logarithm. Experiment 3 enlarges the hyperparameter space to 10 dimensions with an ARD kernel and replicates the comparison on new splits.',
  f'Headline results in one line each: tuning cuts RMSE by about {tune:.0f}% in Experiment 1; ln(age) takes DE from {de_o:.2f} to {de_n:.2f} MPa in Experiment 2; and in Experiment 3 DE keeps a small edge of about {gap["mean"]:.2f} MPa.',
  'The right side lists the DE configuration: population 15, F 0.8, CR 0.9, 300 calls including initialization, five seeds, and the log bounds for each parameter.'],
 None, []),
('Exp 1 · Performance Metrics and Benchmarking', 'Section 3: Experiments',
 [f'Experiment 1, raw features. All three models are scored on the same 204 holdout rows. Default SVR has an RMSE of {def_o:.2f} MPa and R² of {dflt["r2"]:.2f}. Random Search reaches {rs_o:.2f} and DE {de_o:.2f} MPa, both with R² about {de["r2"]["mean"]:.2f}.',
  f'So tuning cuts the error by about {tune:.0f}%. But DE and Random Search differ by only {abs(rs_o - de_o):.4f} MPa, about 0.1%, well inside the seed-to-seed spread. On raw features, the two tuners are essentially equivalent.'],
 {'what': 'A table of holdout RMSE, MAE (both in MPa, lower is better) and R² (higher is better).',
  'how': 'Read the RMSE column top to bottom: 9.9 → 6.23 → 6.23. Then compare the two tuned rows: the gap is far smaller than the ± SD.',
  'stress': '"± value" is the sample standard deviation over five optimizer seeds on one split. It shows optimizer variability, not dataset uncertainty.'},
 [('Then why use DE at all?', 'In 3-D with 300 calls, Random Search is already strong. The next figures and Experiment 3 show where DE differs: how it searches, and how it holds up in higher dimensions.'),
  ('Is the 0.008 MPa difference significant?', 'No; we do not claim significance. It is smaller than the seed SD.')]),
('Exp 1 · Validation Convergence', 'Section 3: Experiments',
 [f'This plot shows how fast each search finds good settings. Both methods drop steeply in the first few dozen calls and then flatten. By the end, DE averages {final["de"]["validation"]["mean"]:.2f} MPa validation RMSE and Random Search {final["random_search"]["validation"]["mean"]:.2f}.',
  'The message: with only three variables, a few hundred random samples already land in the good region, so Random Search is a strong baseline here.'],
 {'what': 'Best-so-far cross-validation RMSE (y, MPa) against the number of objective calls (x, 0 to 300). Ten lines: five DE seeds and five Random Search seeds.',
  'how': 'Each line only moves down, in steps: a step is the moment a better candidate is found. Point to the steep drop in the first ~50 calls, then the long flat tail.',
  'stress': 'This is validation (CV) error, the quantity the optimizer actually minimizes, not holdout error.'},
 [('Why are the lines step-shaped?', 'They show the best value found so far; it only changes when a new best appears.')]),
('Exp 1 · Where Each Search Looked', 'Section 3: Experiments',
 ['This is the most informative picture of how the two methods differ. Each dot is one candidate that was evaluated, placed by its C and γ, and coloured by its CV error: yellow is good, purple is bad.',
  'Random Search, on the left, spreads its 1,500 evaluations uniformly, so most land in the purple, bad region. DE, on the right, quickly concentrates in the yellow band: high C, γ around 0.01 to 0.1. It spends its budget where it matters.',
  'That behaviour does not help much in 3-D, because uniform samples still hit the band. It becomes important when the space grows, which is what Experiment 3 tests.'],
 {'what': f'Two scatter plots of all evaluated candidates (5 seeds × 300 calls each). x = {L10} C, y = {L10} γ; colour = CV RMSE in MPa (yellow ≈ 6, purple ≥ 12, capped). ε is the third variable and is not shown.',
  'how': 'Compare the density of dots. Left: an even cloud. Right: a dense yellow cluster around log C 2 to 4 and log γ −1 to −2.',
  'stress': 'Many DE points sit on the right edge, log C = 4: the best region touches the upper bound for C.'},
 [('Many DE points sit on the C bound. Were the bounds too narrow?', 'Possibly the optimum lies near or beyond C = 10<super>4</super>. The bounds were frozen in the protocol before the runs and the error surface is flat there, so we did not widen them after seeing the results; we list it as a limitation.')]),
('Exp 2 · Why Log-Transform Age?', 'Section 3: Experiments',
 ['Experiment 2 started from the data. On the left, strength is plotted against age on a log axis. Strength rises steeply over the first 28 days and then flattens: roughly logarithmic in age. An RBF kernel with a single γ treats all scaled inputs alike, so a raw age column wastes model capacity on that curve.',
  'So we replace age with ln(age) and keep everything else from Experiment 1. To be transparent: we chose this after a development-only probe, where CV RMSE fell from 5.85 to 4.97 MPa, and we wrote the protocol before the full runs.'],
 {'what': 'Left: compressive strength (MPa) vs age in days on a log x-axis. Right: histogram of strength over the 826 development rows.',
  'how': 'On the left, follow the vertical columns of points, one per test age (for example 3, 7, 14, 28, 56 and 90 days): the column centres climb quickly and then level off. On the right, note that strength spans about 2 to 82 MPa, centred around 35.',
  'stress': 'Because the x-axis is already logarithmic, the steady rise in the early columns is the visual hint that log(age) is the natural scale.'},
 [('Did you choose ln(age) by looking at the holdout?', 'No. It came from a development-only CV probe. We disclose that the holdout had already been inspected in Stage 1 for the baselines.')]),
('Exp 2 · Results with ln(age)', 'Section 3: Experiments',
 [f'Every method improves with ln(age). Default SVR goes from {def_o:.2f} to {def_n:.2f} MPa. Random Search goes from {rs_o:.2f} to {rs_n:.2f}, and DE from {de_o:.2f} to {de_n:.2f}, a {logg:.1f}% reduction; DE\'s R² rises from {de["r2"]["mean"]:.3f} to {r2("log_age","rand/1/bin"):.3f}.',
  f'This is the biggest single improvement in the whole project: a better input representation helped more than any optimizer. DE now sits {rs_n - de_n:.2f} MPa below Random Search, and with a smaller spread across seeds.'],
 {'what': 'Grouped bars: holdout RMSE (MPa) per method; grey = raw features (Experiment 1), blue = ln(age). Error bars = ± SD over five seeds.',
  'how': 'Compare grey vs blue within each group (effect of the representation), then compare the blue bars across groups (effect of the method).',
  'stress': 'The DE error bar is visibly narrower than Random Search\'s: DE is more consistent across seeds.'},
 [('Is the 0.13 MPa DE advantage real?', 'On one split it is within seed spread, which is exactly why Experiment 3b repeats the comparison on new splits.')]),
('Exp 2 · DE Variant Ablation', 'Section 3: Experiments',
 ['Next we asked whether a smarter DE variant helps. current-to-best/1 pulls each candidate toward the current best; jDE adapts F and CR for each individual during the run. All variants get the same 300 calls.',
  f'The answer is no meaningful difference: rand/1/bin {de_n:.2f}, current-to-best {agg["log_age","current-to-best/1/bin"]["holdout_rmse"]["mean"]:.2f}, jDE {agg["log_age","jDE"]["holdout_rmse"]["mean"]:.2f} MPa, all within seed spread. Adding two water ratio features helps only slightly ({agg["log_age_ratios","rand/1/bin"]["holdout_rmse"]["mean"]:.2f}). Again, representation mattered far more than the optimizer variant.'],
 {'what': 'Left: mean best-so-far CV RMSE vs objective calls, with shaded min–max bands over 5 seeds, for Random Search and three DE variants. Right: holdout RMSE bars (± SD).',
  'how': 'Left: all curves end close together near 4.9 to 5.0 MPa; Random Search (grey) ends highest. Right: the DE bars overlap within their error bars; Random Search has the widest error bar.',
  'stress': 'jDE starts slower (it is still learning its F and CR) but catches up by the end.'},
 [('Why did jDE not win?', 'With only 3 variables and 300 calls, the fixed settings are already adequate; self-adaptation pays off more on harder, longer searches.')]),
('Exp 3a · ARD Kernel: 10-D Hyperparameter Space', 'Section 3: Experiments',
 ['Experiment 3 tests the hyperparameters themselves. An ARD kernel gives each of the 8 inputs its own γ, so with C and ε the search space has 10 dimensions instead of 3. Each run gets 1,500 calls, and DE uses a population of 50.',
  f'The left panel is the selection metric, validation RMSE. Random Search gets worse in 10-D, from {v("shared","RandomSearch"):.2f} to {v("ard","RandomSearch"):.2f} MPa, because uniform sampling spreads too thinly. DE holds steady, {v("shared","rand/1/bin"):.2f} to {v("ard","rand/1/bin"):.2f}. That is the scaling advantage we saw in the search-space plot.',
  'But ARD itself does not improve accuracy over a single shared γ, so the simpler kernel is enough for this data.'],
 {'what': 'Two bar panels, 1,500 calls per run, mean ± SD over 5 seeds; grey = Random Search, blue = DE. Left: validation RMSE (what selection used). Right: holdout RMSE (scored once).',
  'how': 'In the left panel compare bars 1→3 (Random Search, 3-D to 10-D: rises) and 2→4 (DE: nearly flat). Then point at the right panel\'s large error bars.',
  'stress': f'The y-axis starts at 4.0 MPa, which exaggerates the bar differences. DE\'s ARD holdout mean ({v("ard","rand/1/bin","holdout_rmse"):.2f}) looks best but its SD is about {ard["ard","rand/1/bin"]["holdout_rmse"]["std"]:.2f} MPa, so we do not claim it.'},
 [('Why give the 10-D runs more calls?', 'Higher dimension needs more evaluations; both methods got the same 1,500, and the 3-D control was rerun with 1,500 too for a fair comparison.')]),
('Exp 3b · Replication on Five New Splits', 'Section 3: Experiments',
 [f'Finally, is DE\'s small edge real or a property of one particular split? We reran the ln(age) comparison on five new outer group splits plus the original one.',
  f'Each pair of bars is Random Search error minus DE error, so positive means DE did better. On validation DE wins on {de_val_better} of {nsplit} splits; on holdout, {de_hold_better} of {nsplit}. The mean holdout gap is {gap["mean"]:.2f} MPa with SD {gap["sd"]:.2f}.',
  'So DE has a small but consistent edge. Because the splits share data, this is descriptive evidence, not a significance test.'],
 {'what': f'For each outer split (x-axis: split seed; 42 is the original), the difference RMSE(Random Search) − RMSE(DE) in MPa. Grey = validation, blue = holdout. Above zero favours DE.',
  'how': f'Point out that all grey bars are positive. Blue bars are positive except split {worst["split"]} ({worst["d_holdout"]:+.2f} MPa), where Random Search did slightly better on holdout.',
  'stress': 'Each bar already averages five optimizer seeds.'},
 [('Why not run a statistical test?', 'The six splits overlap (they reuse the same rows), which violates the independence a standard test assumes. Non-overlapping splits or nested CV are in our future scope.')]),
('Key Findings', 'Section 4: Conclusion',
 [f'Putting it together. Experiment 1: tuning matters, cutting RMSE by {tune:.1f}%, but DE and Random Search tie on raw features. Experiment 2: the input representation matters most, with ln(age) lowering DE\'s error by another {logg:.1f}%, and DE variants make no real difference. Experiment 3: in a 10-D space Random Search degrades while DE does not, although ARD itself adds no accuracy.',
  f'Across splits, DE has a small, consistent edge of about {gap["mean"]:.2f} MPa. The reason it holds up is visible in the search-space plot: DE concentrates its evaluations in the good region instead of sampling uniformly.'],
 None, []),
('Advantages', 'Section 4: Conclusion',
 ['What our approach offers: an explicit DE implementation with tested operators; a clear gain over default SVR; robustness in a higher-dimensional space; leakage control through group splits and fold-local scaling; an auditable equal budget for every method; and full reproducibility, with 57 passing tests, checksummed results and locked dependencies.'],
 None, []),
('Limitations', 'Section 4: Conclusion',
 ['We want to be clear about what the evidence cannot show. It is one public dataset with one main holdout; the five extra splits overlap. The ± values show optimizer variability, not dataset uncertainty. DE\'s edge over Random Search is small and untested for significance. The baseline and Random Search holdout scores were computed before DE\'s, and ln(age) and ARD were motivated by development-only probes. Finally, a finite search cannot prove a global optimum, and we have not validated the model in the field.'],
 None, []),
('Future Scope', 'Section 4: Conclusion',
 ['Next steps: test a frozen model on external laboratory data; use non-overlapping outer splits or nested group cross-validation; study DE control settings systematically; add PSO or GA under the same equal-budget protocol; examine errors by age group; and run enough independent splits for a proper significance test of DE\'s edge.'],
 None, []),
('References', 'Section 4: Conclusion',
 ['These are our main sources: the UCI dataset and Yeh\'s paper; the prior work on this dataset; Storn and Price, who introduced DE; the Medium article we used for DE\'s advantages and caveats; Bergstra and Bengio on Random Search; and the SVR tutorial. The links are clickable, and the full bibliography is in the report.'],
 None, []),
('Thank You', 'Closing',
 [f'To close with three messages: tuning helps, cutting error by {tune:.1f}%; representation matters most, with ln(age) cutting DE\'s error by {logg:.1f}%; and DE\'s edge over Random Search is real but small, about {gap["mean"]:.2f} MPa, and it grows with the size of the search space. Thank you; we are happy to take questions.'],
 None, []),
]


def thumbs():
    pdf = pdfium.PdfDocument(str(DECK_PDF))
    assert len(pdf) == len(SLIDES), f'deck has {len(pdf)} slides, script has {len(SLIDES)}'
    for page in pdf:
        buf = BytesIO(); page.render(scale=1.1).to_pil().save(buf, 'PNG'); buf.seek(0)
        yield buf


def boxed(rows, fill):
    t = Table([[r] for r in rows], colWidths=[17 * cm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), fill), ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 9),
                           ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    return t


def footer(c, doc):
    c.setFont('Arial', 8); c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.2 * cm, 'Concrete Strength DE–SVR · SEE speaker script')
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))


story = [Paragraph('Speaker Script', TITLE),
         Paragraph('Concrete Compressive Strength Prediction Using Differential Evolution–Optimized Support Vector Regression', H),
         Spacer(1, 8),
         Paragraph('One page per slide. Each page has the slide thumbnail, what to <b>say</b> (written to be spoken, roughly 45–90 seconds per slide), a <b>figure guide</b> for slides with a figure or table (what it shows, how to walk through it, what to stress), and <b>likely questions</b> with short answers.', base),
         Paragraph('All numbers are computed from the saved results in <font face="Arial-Bold">results/</font> when this script is built, so they match the slides. Rebuild with <font face="Arial-Bold">uv run --script presentation/scripts/build_speaker_script.py</font> after re-exporting the deck PDF.', base),
         Paragraph('Three rules for the talk: say "essentially equivalent" for Experiment 1 and "small but consistent" for DE\'s edge; never claim statistical significance; and when asked about the holdout, mention that the baseline scores were computed in Stage 1, before DE.', base),
         PageBreak()]
for n, ((title, section, say, fig, qs), img) in enumerate(zip(SLIDES, thumbs()), 1):
    block = [Paragraph(f'Slide {n} · {title}', H), Paragraph(section, SUB), Image(img, width=13 * cm, height=13 * cm * 742 / 1320), Spacer(1, 8),
             Paragraph('Say', LABEL)]
    story.append(KeepTogether(block))
    story += [Paragraph(p, SAY) for p in say]
    if fig:
        story += [Paragraph('Figure guide', LABEL),
                  boxed([Paragraph(f'<b>What it shows:</b> {fig["what"]}', BOXT), Paragraph(f'<b>How to walk through it:</b> {fig["how"]}', BOXT),
                         Paragraph(f'<b>Stress:</b> {fig["stress"]}', BOXT)], TINT)]
    if qs:
        story += [Paragraph('Likely questions', LABEL), boxed([Paragraph(f'<b>Q: {q}</b><br/>A: {a}', BOXT) for q, a in qs], NOTE)]
    story.append(PageBreak())
story.pop()
doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                        title='Speaker Script: Concrete Strength DE–SVR', author='R V Abhishek; Sushanth S; Ullas N; Vedantha V V')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f'Wrote {OUT.relative_to(ROOT)} for {len(SLIDES)} slides.')
