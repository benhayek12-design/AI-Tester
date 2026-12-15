# Setup questionnaire - decide once, write it down where every run reads it

Each answer goes into one file. Every round reads those files; no run should ever ask these again.
Change them between rounds, not during one (archive first: `python _tools/archive_run.py "name"`).

1. **Which models compete?** Name each one and where it runs. Goes into `_shared/models.yaml`, one entry each,
   `enabled: true`. The control panel's Models tab adds local and subscription models for you.
2. **How is each one reached?** An API key, a Claude or ChatGPT plan, or your own GPU. Keys go into `.env`
   (copy `.env.example`); plans: [subscriptions.md](subscriptions.md); local servers: [local-models.md](local-models.md).
3. **Who judges writing and summaries?** The judge model and whether it runs on an API key or your Claude plan.
   Goes under `judge:` in `_shared/competition.yaml` (one click in the panel's Settings tab).
4. **How much spot-checking will you do?** How many judged answers per model and category, and the most in total.
   Goes under `review:` in `_shared/competition.yaml`.
5. **Do all categories count the same?** If not, the weights go under `category_weights:` in `_shared/competition.yaml`.
6. **Do you run local models, and on what GPU?** Check its sensor works: `python stages/02_run/02_local/tools/gpu_guard.py`.
   Different heat limits go into `stages/02_run/02_local/references/safety.yaml`.
7. **What is your budget for cloud tokens?** Decide which categories and models to run first; `--dry-run` shows
   exactly what would be asked before anything is sent.
