import argparse
import asyncio
import json
import csv
import os
import logging
from datetime import datetime

from src.simulation.scenario import ScenarioManager
from src.simulation.clock import VirtualClock
from src.transport.api_client import ApiClient
from src.simulation.engine import Engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

async def main():
    parser = argparse.ArgumentParser(description="Run the event-driven ecommerce simulator.")
    parser.add_argument("--scenario", type=str, default="baseline", help="Scenario to run (baseline, black_friday, christmas)")
    parser.add_argument("--agents", type=int, help="Override number of agents")
    args = parser.parse_args()

    # Load configuration
    config_path = f"config/{args.scenario}.yaml"
    if not os.path.exists(config_path):
        logger.error(f"Configuration file {config_path} not found.")
        return
        
    scenario_mgr = ScenarioManager(config_path)
    sim_config = scenario_mgr.simulation_config
    
    num_agents = args.agents if args.agents else sim_config.get("agents", 100)
    
    # Load catalog
    catalog_path = "data/products.json"
    try:
        with open(catalog_path, 'r') as f:
            catalog = json.load(f)
    except Exception as e:
        logger.error(f"Failed to load catalog from {catalog_path}: {e}")
        return

    # Setup clock
    v_start_str = sim_config.get("virtual_start", "2026-07-25T00:00:00Z")
    virtual_start = datetime.strptime(v_start_str, "%Y-%m-%dT%H:%M:%SZ")
    scale = sim_config.get("simulated_seconds_per_real_second", 432.0)
    clock = VirtualClock(virtual_start, scale)
    
    # Setup API Client
    api_client = ApiClient(base_url="http://localhost:8000", batch_size=50, flush_interval_sec=1.0)
    
    # Setup Engine
    engine = Engine(clock, api_client, scenario_mgr.scenario_config, catalog, num_agents)
    ground_truth = engine.initialize_agents()
    
    # Write Ground Truth
    gt_dir = "../experiments/ground-truth"
    os.makedirs(gt_dir, exist_ok=True)
    gt_path = os.path.join(gt_dir, f"ground_truth_{args.scenario}_{num_agents}.csv")
    with open(gt_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "true_profile", "scenario"])
        writer.writeheader()
        writer.writerows(ground_truth)
    logger.info(f"Wrote ground truth to {gt_path}")

    # Run simulation
    duration_real_minutes = sim_config.get("duration_real_minutes", 10.0)
    await engine.run(duration_real_minutes)
    
    logger.info("Simulation completed successfully.")

if __name__ == "__main__":
    asyncio.run(main())
