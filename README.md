# Wake the Cat (You Can't)

![make.fun competition](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)
![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qaz19qpl/alarm-cat-20261217/rank.svg)
![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qaz19qpl/alarm-cat-20261217/reward.svg)

An entry for the [World's Worst Alarm Clock: Wake the Cat](https://make.fun/c/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) competition on [make.fun](https://make.fun).

One caption-free picture: a tiny, exhausted alarm clock rings its twin bells,
waves a hand bell, sweats, screams, and shouts through a megaphone bigger than
itself — while an enormous orange cat, sleep mask pushed up on its forehead,
sleeps straight through all of it under a rising sun. A dented cymbal and a
drained coffee cup mark the attempts that already failed.

## How it works

`main.py` draws the whole scene from scratch with the Python standard library
only — no third-party packages, no fonts, and no text anywhere in the picture.
It renders at twice the final size and box-downsamples for smooth edges, then
writes a deterministic 1024x1024 PNG to `/output/entry.png` (about 62 KB,
well under the 1 MiB cap). Same code, same bytes, every run.

## Run it

```sh
python3 -P -s main.py
```

Referral code: mq95vk6b
