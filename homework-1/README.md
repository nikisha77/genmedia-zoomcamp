# Homework 1: GPU Media Worker

## Idea
A cartoon character sheet of an original anxious-but-brave dog (pink, purple sweater),
shown in 10 poses and expressions. I chose it because I love cowardly-hero cartoons, and a
character sheet tests how consistently a model keeps one character across many generations.

## Setup
- Modality: Image
- Model: Sana 1.6B 
- How I ran it: Endpoint, called from my laptop (`POST /v1/images/generations`)
- GPU: NVIDIA RTX PRO 6000 (`gpu-rtx6000`), 1 GPU, 24 vCPUs, 218 GiB RAM
- Capacity: preemptible, following the spot price (no cap)
- Region: us-central1
- Prompts: see `prompts.txt` (same base description, 10 poses). Seed 42 for every image.
- Deployment settings: see `deploy-command.md`


## Timings (10 assets, one run)

| # | Pose | Seconds | Retries |
|---|------|---------|---------|
| 1 | scared, trembling | 3.077 | 0 |
| 2 | screaming in terror | 2.980 | 0 |
| 3 | nervous smile | 2.956 | 0 |
| 4 | hiding behind a chair | 6.978 | 1 |
| 5 | standing bravely | 4.813 | 0 |
| 6 | sleeping | 6.108 | 0 |
| 7 | surprised, jumping | 2.881 | 0 |
| 8 | happy, wagging tail | 5.225 | 0 |
| 9 | confused, tilted head | 5.100 | 0 |
| 10 | running away | 3.498 | 0 |

- **Median per asset: 4.156 s** (mean 4.362 s)
- Sum of generation times: 43.617 s; wall clock for the whole loop: 50.666 s
- Raw data: `results/timings.json`

Notes:
- Asset 4 failed once with `IncompleteRead` (the response download was cut off) and the script
  retried. Its time (6.978 s) is for the successful attempt only. The failed attempt (about 4.0 s)
  still used GPU time and is billed, so I count it in the cost math.
- Times are measured from my laptop, so they include the network round trip and the image download,
  not only GPU time.