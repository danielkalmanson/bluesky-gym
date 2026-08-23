# MDP variants

One file per MDP idea, each a `CompetitionEnv`/`CompetitionZooEnv` subclass
overriding `_get_obs`, `_get_reward`, `_get_action`. Variants are never
overwritten — copy a template, give it a name, wire it into a config.

## Adding a new MDP

1. Copy `template_single_agent.py` (or `template_multi_agent.py`) to
   `<your_mdp_name>.py` and rename the class.
2. Implement the three hooks. Leave `_get_info` / `_update_metrics` alone —
   scored metrics are fixed on the base class.
3. Point a config's `env_class` at it:

   ```python
   env=EnvConfig(
       mode="single_agent",  # or "multi_agent"
       env_class="experiments.envs.mdps.<your_mdp_name>.<YourClass>",
   ),
   ```

4. Train / evaluate as usual:

   ```bash
   python -m experiments.train --config <your_config>
   python -m experiments.evaluate --config <your_config> --episodes 20
   ```

Multiple MDP files can exist side by side — pick which one runs by pointing a
config at it, rather than editing one file in place.
