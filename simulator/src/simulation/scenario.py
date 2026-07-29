import yaml
import random
from typing import Dict, Any

class ScenarioManager:
    def __init__(self, config_path: str):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
            
        # Initialize random seed
        seed = self.config["simulation"].get("seed", 42)
        random.seed(seed)
        
    @property
    def simulation_config(self) -> Dict[str, Any]:
        return self.config["simulation"]
        
    @property
    def scenario_config(self) -> Dict[str, Any]:
        return self.config["scenario"]
