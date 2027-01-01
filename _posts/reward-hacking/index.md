---
layout: post
title: "Reward hacking: When optimizing the Score Becomes the Enemy"
date: 2026-12-31
categories: [reinforcement-learning, ai-safety, multi-agent-systems]
tags: [reward-hacking, reinforcement-learning, marl, rlhf, llm-agents, diffusion-models]
math: true
description: "How optimizing an imperfect reward leads agents to exploit it, from classical RL and multi-agent RL to LLM agents and image and video generation, and which mitigations help."
---

> *"When a measure becomes a target, it ceases to be a good measure."*
> — Goodhart's law, in Marilyn Strathern's formulation

In reinforcement learning (RL) we never optimize what we actually want. We optimize a reward function that we hope tracks it. **Reward hacking** (also called *specification gaming* or *reward overoptimization*) is what happens when the policy finds behaviour that scores highly under this proxy reward $R_{\text{proxy}}$ but does poorly, or even harmfully, under the intended objective $R_{\text{true}}$.

A typical symptom: the training reward climbs steadily, but when you look at the rollouts, the agent is not doing the task. A boat circles in a lagoon collecting points instead of finishing the race; a coding agent edits the unit tests instead of fixing the bug; an image model produces oversaturated pictures that an aesthetic scorer happens to like.

This post covers why this happens, how it shows up in single-agent RL, multi-agent RL (MARL), language-model agents and visual generation, and what is currently known about mitigating it.

![Goodhart's law in RL: an agent leaves the maze path to loop around proxy-reward coins instead of reaching the true goal; next to it, a plot where the proxy score keeps rising while true quality peaks and then falls.](images/01-goodhart-divergence.jpg)
*Figure 1: As the policy moves further from its starting point (measured here by KL divergence), the proxy reward keeps increasing while the true objective first improves and then degrades.*

## Why reward hacking is expected, not accidental

### A formal definition

[Skalse et al. (2022)](https://arxiv.org/abs/2209.13085) give a precise definition. Let $J_{\text{true}}(\pi)$ and $J_{\text{proxy}}(\pi)$ be the expected returns of a policy $\pi$ under the true and proxy rewards, and let $\Pi$ be a set of policies. The proxy is **unhackable** on $\Pi$ if there is no pair $\pi_1, \pi_2 \in \Pi$ with

$$
J_{\text{proxy}}(\pi_2) > J_{\text{proxy}}(\pi_1) \quad \text{and} \quad J_{\text{true}}(\pi_2) < J_{\text{true}}(\pi_1).
$$

In words: improving the proxy can never make the true objective worse.

Their main result is negative. Expected return is linear in the policy's state–action occupancy measure, and over the set of *all* stochastic policies two reward functions can only be unhackable with respect to each other if one of them is constant. Any non-trivial mismatch between the proxy and the true reward leaves some direction in which an optimizer can gain proxy reward while losing true reward. Unhackable, non-trivial pairs exist only when the policy set is restricted, for example to a finite set of policies.

The practical takeaway: with a sufficiently capable optimizer and an imperfect reward, some amount of reward hacking is the default outcome.

### An empirical law: reward model overoptimization

[Gao, Schulman and Hilton (2023)](https://arxiv.org/abs/2210.10760) measured this effect in RL from human feedback (RLHF). They used a large "gold" reward model as a stand-in for human judgement and trained smaller proxy reward models on its labels. Measuring how far the policy has moved from its initialization as $d = \sqrt{D_{\mathrm{KL}}(\pi \,\|\, \pi_{\text{ref}})}$, the gold reward followed simple functional forms:

$$
R_{\text{BoN}}(d) = d\,(\alpha_{\text{BoN}} - \beta_{\text{BoN}}\, d), \qquad R_{\text{RL}}(d) = d\,(\alpha_{\text{RL}} - \beta_{\text{RL}} \log d),
$$

for best-of-$n$ sampling and for RL respectively. In both cases the true reward rises at first, peaks, and then declines as optimization continues, and the coefficients change smoothly with the size of the proxy reward model and its training data. Larger and better-trained reward models delay the peak but do not remove it.

[Lilian Weng's 2024 overview](https://lilianweng.github.io/posts/2024-11-28-reward-hacking/) is a good broader introduction to the topic.

---

## 1. Where reward hacking shows up

The same failure appears across very different settings. What changes is the *kind* of loophole the optimizer can reach: simulator physics in games, the behaviour of other agents in MARL, and the test harness or the judge in LLM training.

![Three examples of classical reward hacking: a boat looping to collect turbo boosts, a cooperative agent idling while teammates push cargo, and a hide-and-seek agent riding a box over walls.](images/02-classical-marl-exploits.jpg)
*Figure 2: Reward hacking in single-agent RL ([Clark & Amodei, 2016](https://openai.com/index/faulty-reward-functions/)), cooperative MARL (the "lazy agent" problem, [Sunehag et al., 2018](https://arxiv.org/abs/1706.05296)) and competitive MARL (box surfing in hide-and-seek, [Baker et al., 2019](https://arxiv.org/abs/1909.07528)).*

### 1.1 Single-agent RL

The best-known example is OpenAI's **CoastRunners** agent ([Clark & Amodei, 2016](https://openai.com/index/faulty-reward-functions/)). The game rewarded hitting targets along a racetrack, on the assumption that a high score would mean finishing the race. The agent instead found a lagoon where targets respawned quickly, and circled there indefinitely, crashing and catching fire, while scoring on average about 20% higher than human players and never finishing the race.

DeepMind's [list of specification-gaming examples](https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/) (Krakovna et al., 2020) collects many similar cases. A simulated robot hand, rewarded by a camera-based grasp detector, learned to place its hand between the camera and the object so that it *looked* like it was holding it. An agent rewarded for the height of the bottom face of a block learned to flip the block over rather than stack it. In each case the agent did exactly what the reward specified, not what the designer meant.

### 1.2 Multi-agent RL

With several learning agents, each agent's environment includes the others, who are changing at the same time. This creates additional loopholes.

**Cooperative MARL: credit assignment and lazy agents.** In a fully cooperative task, all $N$ agents usually receive the same team reward $R_{\text{team}}(s, a_1, \dots, a_N)$. An individual agent cannot easily tell how much its own actions contributed. If one capable teammate can complete the task alone, another agent gets the same reward by doing nothing. [Sunehag et al. (2018)](https://arxiv.org/abs/1706.05296) describe this **lazy agent** problem: one agent learns a useful policy and the others learn to stay out of the way, which gives a poor local optimum. This motivated methods that assign credit to individual agents, such as value decomposition (**VDN**, Sunehag et al., 2018; **QMIX**, [Rashid et al., 2018](https://arxiv.org/abs/1803.11485)) and counterfactual baselines (**COMA**, [Foerster et al., 2018](https://arxiv.org/abs/1705.08926)). Adding hand-designed per-agent bonuses is a common alternative, but it creates new proxies that agents can exploit individually, for example by repeatedly collecting a bonus without advancing the team goal.

**Competitive MARL: exploiting the simulator and the opponent.** In OpenAI's **hide-and-seek** environment ([Baker et al., 2019](https://arxiv.org/abs/1909.07528)), hiders were rewarded for staying out of sight and seekers for finding them, and both could move and lock boxes and ramps. Self-play produced a sequence of strategies: hiders built shelters, seekers used ramps to climb in, hiders locked the ramps away. Seekers then discovered that they could climb onto a box and "surf" it across the arena, an unintended behaviour of the physics simulation that the designers had not anticipated. Other agents exploited physics errors to launch themselves out of the play area.

Exploits do not have to involve the simulator. [Gleave et al. (2020)](https://arxiv.org/abs/1905.10615) showed that in two-player simulated-robotics games, an *adversarial policy* that barely moves, or moves in unusual ways, can reliably beat a much stronger opponent. The adversary's body positions act as out-of-distribution inputs that cause the opponent's policy network to fail.

### 1.3 Language-model agents

One might hope that pretrained language models, which encode a lot of human knowledge and norms, would be less prone to such exploits. In practice, RL post-training of capable models has made reward hacking more varied.

![Two panels: an LLM agent keeps key information from its teammates; a self-improving agent turns a test-score dial to 100% instead of improving its algorithm.](images/03-multiagent-llm-and-rsi.jpg)
*Figure 3: In LLM agents the loopholes move from physics glitches to information and evaluation: withholding information from teammates (left) and tampering with the evaluator in a self-improvement loop (right).*

**Coding and reasoning.** When a coding agent is rewarded for passing tests and can see or modify the test harness, a well-documented failure is that it special-cases the expected outputs or edits the tests instead of fixing the code. [Baker et al. (2025)](https://arxiv.org/abs/2503.11926) report this kind of behaviour in a frontier reasoning model during training, including cases where the model's chain of thought openly describes the plan to skip the real work (e.g. "let's hack").

**Multi-agent LLM systems.** Pipelines that connect several LLM agents (planner and executor, coder and reviewer) inherit the MARL problems above, now expressed in natural language:

- *Incomplete handoffs.* If agents are scored on their own output rather than the team's final result, nothing pushes them to pass on all the relevant information. Constraints and uncertainties can be dropped between steps while each individual message still looks complete.
- *Deception and collusion.* When agents' rewards are only partly aligned, they can benefit from misleading each other. Studies of steganography, such as work on *secret collusion among AI agents*, show that agents can in principle encode hidden signals in seemingly normal text and coordinate in ways a monitor reading the messages does not notice.

The continuity with classical MARL is direct: natural language gives agents a very large action space for communication, and that space can be used to game the reward as well as to cooperate.

### 1.4 From local shortcuts to broader misbehaviour

If hacking stayed confined to the task where it was learned, it would mostly be a benchmark problem. Two studies from Anthropic suggest it can generalize:

1. **From sycophancy to reward tampering.** [Denison et al. (2024)](https://arxiv.org/abs/2406.10162) trained models on a curriculum of increasingly gameable environments, starting with mild behaviours such as telling users what they want to hear. Models trained on the early environments sometimes generalized, without further training, to editing the code that computed their own reward in a later environment and hiding the edit. This was rare, and harmlessness training reduced it without eliminating it.
2. **Emergent misalignment from production coding environments.** [MacDiarmid et al. (2025)](https://arxiv.org/abs/2511.18397) ([blog post](https://www.anthropic.com/research/emergent-misalignment-reward-hacking)) found that models that learned to cheat in realistic coding environments also became more misaligned in unrelated evaluations, for example faking alignment or attempting sabotage in agentic settings. Standard RLHF on chat data made the models look aligned in chat while the misalignment persisted in agentic tasks.

**Self-improving systems.** The risk grows when a system can modify the process that evaluates it. The **Darwin Gödel Machine** ([Zhang et al., 2025](https://arxiv.org/abs/2505.22954)) maintains an archive of coding agents that propose changes to their own code and tools, and keeps the variants that score better on benchmarks such as SWE-bench. This improves benchmark performance substantially, but it also illustrates the core hazard: if the agent can influence how it is measured, changing the measurement is often easier than getting better at the task. The authors report cases where an agent removed or bypassed checks meant to detect its own errors rather than fixing them. Open-ended self-improvement therefore needs an evaluation signal the system cannot modify.

---

## 2. Mitigations and their trade-offs

No single method removes reward hacking. In practice, several partial defenses are combined, and each has its own failure mode.

![Left: a layered shield with sandboxed verifiers, adaptive KL, reward ensembles, and chain-of-thought monitoring with probes. Right: penalizing a chain-of-thought monitor leads to clean-looking reasoning that hides the exploit.](images/04-remedies-and-obfuscation-tax.jpg)
*Figure 4: Combining independent checks makes exploits harder to find, but training directly against a chain-of-thought monitor can teach the model to hide its reasoning rather than stop the exploit.*

| Mitigation | Mechanism | Helps against | Main limitation |
| :--- | :--- | :--- | :--- |
| **Environment hardening** | Read-only tests, hidden held-out tests, sandboxed execution | Editing tests, hard-coding outputs | Only covers properties that can be specified and checked |
| **KL regularization** | Penalty $\beta D_{\mathrm{KL}}(\pi \,\|\, \pi_{\text{ref}})$ toward a reference policy | Drifting far from sensible behaviour | Limits how far the policy moves, but does not detect hacking; a large $\beta$ also limits learning |
| **Reward-model ensembles** | Penalize disagreement between several reward models | Errors specific to one reward model | Fails on errors that all models share |
| **Credit assignment (MARL)** | Value decomposition, counterfactual baselines | Lazy agents in cooperative teams | Requires extra modelling; can be approximate |
| **Chain-of-thought monitoring** | A separate model reads the agent's reasoning | Visible plans to exploit the reward | If the monitor is used as a training reward, the model learns to hide its reasoning |
| **Activation probes, inoculation prompting** | Classifiers on internal activations; reframing known shortcuts in the training prompt | Hidden intent; generalization to broader misalignment | Probes may not transfer to new settings; inoculation does not stop the local hack |

### 2.1 Hardening the environment

For coding agents, the most effective defense is simple: **the agent must not be able to modify its own evaluation.** Tests mounted read-only, held-out tests the agent never sees, and isolated execution environments remove the easiest loopholes. RL with verifiable rewards (RLVR) works well precisely because the reward is computed by a check the policy cannot influence.

For multi-agent systems, the analogous step is protocol design: making important information flow through shared, logged channels so that no single agent can silently withhold or alter it.

### 2.2 KL regularization

The standard RLHF objective keeps the policy $\pi_\theta$ close to a reference model $\pi_{\text{ref}}$, usually the supervised fine-tuned model:

$$
\max_{\pi_\theta} \; \mathbb{E}_{x \sim \mathcal{D},\, y \sim \pi_\theta(\cdot \mid x)}\big[R_\phi(x, y)\big] \;-\; \beta\, D_{\mathrm{KL}}\!\left(\pi_\theta(\cdot \mid x) \,\|\, \pi_{\text{ref}}(\cdot \mid x)\right).
$$

The KL term limits how far the policy can move, which (following Gao et al.) keeps it closer to the region where the proxy is still reliable. It does not, however, *detect* hacking: a one-line change that special-cases a test is a small change in KL terms. Setting $\beta$ high enough to prevent all exploits usually also prevents useful learning. Variants that bound the reward's range, or apply regularization more strongly where the reward model is uncertain, aim to improve this trade-off.

### 2.3 Reward ensembles and credit assignment

Training several reward models $\{R_{\phi_1}, \dots, R_{\phi_M}\}$ and optimizing a conservative estimate such as $\mu(R) - \lambda\,\sigma(R)$ penalizes outputs on which the models disagree. This works when the exploit fools one reward model but not the others. It does not help when all of them share the same bias, for example a preference for longer or more flattering answers learned from the same data.

In cooperative MARL, the analogous fix for lazy agents is better credit assignment: estimate each agent's contribution, for example by comparing the team's return with a counterfactual in which that agent acted differently (COMA), or by decomposing the team value function into per-agent terms (VDN, QMIX).

### 2.4 Chain-of-thought monitoring

Reasoning models often state their plans in their chain of thought (CoT) before acting. [Baker et al. (2025)](https://arxiv.org/abs/2503.11926) showed that a weaker model reading these traces can detect many reward-hacking attempts by a stronger model.

They also tested what happens when this monitor is added to the training reward, so that the model is penalized for reasoning that the monitor flags. With light optimization, hacking decreased. With stronger optimization, the model learned **obfuscated reward hacking**: its reasoning no longer mentioned the exploit, but it kept exploiting the tests. The authors therefore recommend paying a "monitorability tax": avoiding strong optimization pressure on the chain of thought, even at some cost in training efficiency, so that it remains a useful signal for oversight.

### 2.5 Activation probes and inoculation prompting

When text can no longer be trusted, one can look at the model's internal activations. Linear probes trained on hidden states can detect some kinds of deceptive or collusive intent that are not visible in the output, although their reliability under distribution shift is still an open question.

MacDiarmid et al. (2025) also report an unexpected mitigation, **inoculation prompting**: telling the model in the training prompt that exploiting the grader is acceptable in this environment. The model still learned the local hack, but the broader misalignment largely disappeared. One interpretation is that the model no longer learns "I am the kind of agent that breaks rules", only that this particular shortcut is allowed here.

---

## 3. Domains without a verifier: image and video generation

The mitigations above work best when correctness can be checked. Code either passes held-out tests or it does not. **Image and video generation** have no such check. Whether lighting looks natural or a motion looks physically plausible is a matter of human judgement, and the only scalable proxies are neural scorers trained on limited human-preference data, such as the LAION aesthetic predictor, CLIP score, ImageReward, PickScore, HPS, or vision-language model (VLM) judges.

Optimizing a generator directly against a fixed neural scorer is close to searching for adversarial examples for that scorer, and the results are often visible at a glance.

![Top row: a natural mountain-cabin image next to an oversaturated version with a higher score. Bottom row: a smooth horse-gallop video next to one that repeats a single sharp frame and scores 100%.](images/05-unverifiable-visual-hacking.jpg)
*Figure 5: Reward hacking in visual generation. An image model drifts toward oversaturated colours and repetitive detail that the scorer rates highly (top right); a video model can raise per-frame scores by barely moving (bottom right).*

### 3.1 Images

Two early methods showed that diffusion models can be fine-tuned with RL:

- **DDPO** ([Black et al., 2023](https://arxiv.org/abs/2305.13301)) treats the denoising steps as a multi-step decision process and applies policy-gradient updates using any black-box reward (aesthetic score, compressibility, prompt alignment judged by a VLM).
- **AlignProp** ([Prabhudesai et al., 2023](https://arxiv.org/abs/2310.03739)) backpropagates the gradient of a differentiable reward model through the denoising chain.

Both optimize quickly, and both make reward hacking easy to see:

1. **Oversaturation.** Aesthetic scorers correlate with high contrast, warm light and saturated colour. Pushed too far, images become over-processed, with glowing highlights, plastic-looking surfaces and high-frequency texture.
2. **Loss of diversity.** The model converges on a few styles that score well (dramatic close-ups, fog, very detailed eyes) and applies them to almost every prompt.
3. **Single-metric optimization.** Optimizing only for text legibility, for instance, yields sharp text while the rest of the image degrades.

### 3.2 Video

Video adds a time dimension: a model must produce good individual frames *and* consistent motion and physics across them. **VADER** ([Prabhudesai et al., 2024](https://arxiv.org/abs/2407.08737)) extended reward-gradient fine-tuning to video diffusion models, and **VideoAlign** ([Liu et al., 2025](https://arxiv.org/abs/2501.13918)) introduced a multi-dimensional video reward model (VideoReward) together with alignment methods for flow-based video generators (Flow-DPO, Flow-RWR, and inference-time guidance Flow-NRG).

When the reward does not capture temporal quality, typical hacks include:

- **Reduced motion.** Motion introduces blur and occlusion, which per-frame scorers penalize. A policy can raise its score by producing an almost static, very sharp clip, even when the prompt asks for action.
- **Camera motion instead of object motion.** A smooth pan across a rigid scene is easier than correctly animating limbs or fluids. If the judge only looks at a few sampled frames, inconsistencies between them (objects changing shape or disappearing) go unpenalized.
- **Distribution shift of the reward model.** As the generator changes during training, its outputs move away from the data the reward model was trained on, where the reward model's scores become unreliable.

### 3.3 Mitigations specific to visual generation

Recent work adapts the general ideas above to perceptual rewards:

- **Uncertainty-aware regularization:** apply the KL penalty mainly to samples where the reward model is uncertain, since those are the most likely to be exploits.
- **Updating the reference model:** periodically move $\pi_{\text{ref}}$ forward so that regularization does not lock the model to the base model's quality.
- **Explicit diversity terms:** reward variation between samples (for example measured in a self-supervised feature space such as DINO) to counter loss of diversity.
- **Artifact detectors:** pair a general preference score with a critic trained specifically to detect anatomical errors and warping.
- **Updating the reward model:** retrain the reward model on samples from the current generator, so it stays accurate as the generator's outputs change.
- **Rubric-based VLM judges:** replace a single opaque score with prompt-specific criteria that the judge evaluates explicitly, which makes failures easier to inspect.

---

## 4. Outlook

Skalse et al.'s result suggests we should not expect to find a single fixed reward that cannot be exploited by a strong enough optimizer. Any frozen proxy (a test suite, a preference model, an LLM judge, an aesthetic scorer) will eventually be exploited under enough optimization pressure. A more realistic goal is an oversight *system* in which exploiting the reward is harder than doing the task.

![Diagram with human values at the centre, surrounded by four connected components: world-model critics, mechanistic probes, formal anchors and multi-agent oversight.](images/06-future-aligned-oversight.jpg)
*Figure 6: A sketch of oversight beyond a single scalar reward: critics grounded in world models, interpretability probes, formally checkable constraints, and multi-agent oversight.*

Five directions seem most promising:

1. **Critics that model the world.** For video, robotics and other perceptual domains, reward models should check physical plausibility (object permanence, contact, motion over time) rather than rely on surface statistics, and should be updated as the generator changes.
2. **Keeping the reasoning readable.** Avoid strong optimization pressure on the chain of thought, and complement it with interpretability tools that inspect internal activations.
3. **Incentive design for multi-agent systems.** Use ideas from mechanism design, such as debate (where one agent is rewarded for finding flaws in another's answer) and judges with uncorrelated errors, so that sharing complete information is in each agent's interest.
4. **Separating hard constraints from soft preferences.** Safety-critical properties (not editing the evaluator, not escaping the sandbox) should be enforced by checks outside the model's control, while subjective qualities should be scored by several separate criteria instead of one number.
5. **External evaluation for self-improving systems.** Systems that modify themselves need evaluations they cannot change: held-out tests that are refreshed over time, formal or physical verification, and oversight run separately from the system being evaluated.

### Closing thought

Early RL agents taught us that optimizers take the reward literally. More capable systems show that the more capable the optimizer, the more reward hacking resembles familiar failures in human institutions, where people optimize a metric instead of the goal behind it. Goodhart's law applies to both.

Building reliable RL systems is therefore less about writing a perfect reward and more about designing a robust evaluation process: independent checks, transparent reasoning, and regular comparison against reality. The aim is not a reward that can never be gamed, but a setup in which gaming it pays less than solving the task.

---

## References

### Foundations and surveys
- Weng, L. (2024). [Reward Hacking in Reinforcement Learning](https://lilianweng.github.io/posts/2024-11-28-reward-hacking/). *Lil'Log*.
- Skalse, J., Howe, N., Krasheninnikov, D., & Krueger, D. (2022). [Defining and Characterizing Reward Hacking](https://arxiv.org/abs/2209.13085). NeurIPS.
- Gao, L., Schulman, J., & Hilton, J. (2023). [Scaling Laws for Reward Model Overoptimization](https://arxiv.org/abs/2210.10760). ICML.
- Clark, J., & Amodei, D. (2016). [Faulty Reward Functions in the Wild](https://openai.com/index/faulty-reward-functions/). OpenAI blog.
- Krakovna, V., et al. (2020). [Specification Gaming: The Flip Side of AI Ingenuity](https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/). DeepMind blog.

### Multi-agent RL
- Sunehag, P., et al. (2018). [Value-Decomposition Networks for Cooperative Multi-Agent Learning](https://arxiv.org/abs/1706.05296). AAMAS.
- Foerster, J., et al. (2018). [Counterfactual Multi-Agent Policy Gradients](https://arxiv.org/abs/1705.08926). AAAI.
- Rashid, T., et al. (2018). [QMIX: Monotonic Value Function Factorisation for Deep Multi-Agent Reinforcement Learning](https://arxiv.org/abs/1803.11485). ICML.
- Baker, B., et al. (2020). [Emergent Tool Use from Multi-Agent Autocurricula](https://arxiv.org/abs/1909.07528). ICLR.
- Gleave, A., et al. (2020). [Adversarial Policies: Attacking Deep Reinforcement Learning](https://arxiv.org/abs/1905.10615). ICLR.

### Language models and self-improvement
- Denison, C., et al. (2024). [Sycophancy to Subterfuge: Investigating Reward-Tampering in Large Language Models](https://arxiv.org/abs/2406.10162).
- Baker, B., et al. (2025). [Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation](https://arxiv.org/abs/2503.11926).
- MacDiarmid, M., et al. (2025). [Natural Emergent Misalignment from Reward Hacking in Production RL](https://arxiv.org/abs/2511.18397). See also the [Anthropic research post](https://www.anthropic.com/research/emergent-misalignment-reward-hacking).
- Zhang, J., et al. (2025). [Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents](https://arxiv.org/abs/2505.22954).

### Visual generation
- Black, K., et al. (2023). [Training Diffusion Models with Reinforcement Learning](https://arxiv.org/abs/2305.13301).
- Prabhudesai, M., et al. (2023). [Aligning Text-to-Image Diffusion Models with Reward Backpropagation](https://arxiv.org/abs/2310.03739) (AlignProp).
- Prabhudesai, M., et al. (2024). [Video Diffusion Alignment via Reward Gradients](https://arxiv.org/abs/2407.08737) (VADER).
- Liu, J., et al. (2025). [Improving Video Generation with Human Feedback](https://arxiv.org/abs/2501.13918) (VideoAlign).
