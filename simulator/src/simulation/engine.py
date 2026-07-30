import asyncio
import logging
import random
from typing import List
from datetime import datetime, timedelta

from .clock import VirtualClock
from src.agents.base import Agent, AgentState
from src.agents.policy import get_next_action
from src.agents.profiles import ProfileType
from src.transport.api_client import ApiClient

logger = logging.getLogger(__name__)

async def run_agent(agent: Agent, clock: VirtualClock, end_time: datetime, scenario_config: dict, catalog: list, api_client: ApiClient, engine_ref: 'Engine'):
    """
    Simulates a single agent's lifecycle until end_time.
    """
    initial_stagger = random.uniform(0, 120)
    await clock.sleep_until(clock.get_time() + timedelta(seconds=initial_stagger))

    while clock.get_time() < end_time:
        current_time = clock.get_time()
        
        event_type, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog, engine_ref)
        
        # Publish event if action happened
        if event_type:
            event = {
                "user_id": agent.user_id,
                "session_id": agent.session_id or f"SES_{agent.user_id}_NONE",
                "event_type": event_type,
                "source": agent.source,
                "occurred_at": current_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "scenario": scenario_config.get("name", "BASELINE")
            }
            if payload:
                event.update(payload)
                
            api_client.enqueue_event(event)
            engine_ref.total_events += 1

        if next_time >= end_time:
            break
            
        await clock.sleep_until(next_time)

class Engine:
    def __init__(self, clock: VirtualClock, api_client: ApiClient, scenario_config: dict, catalog: list, num_agents: int):
        self.clock = clock
        self.api_client = api_client
        self.scenario_config = scenario_config
        self.catalog = catalog
        self.num_agents = num_agents
        self.global_user_counter = num_agents
        self.agents: List[Agent] = []
        self.total_events = 0
        self._running = False

    async def _eps_monitor(self):
        last_total = 0
        while self._running:
            await asyncio.sleep(1.0)
            current_total = self.total_events
            eps = current_total - last_total
            last_total = current_total
            logger.info(f"Monitor: {eps} events/sec | Total generated: {current_total}")

    def initialize_agents(self) -> List[dict]:
        """
        Creates agents and returns the ground truth list.
        """
        sources = ["web", "mobile", "pos"]
        profiles = list(ProfileType)
        
        ground_truth = []
        for i in range(1, self.num_agents + 1):
            user_id = f"USR{i:05d}"
            profile = random.choice(profiles)
            source = random.choice(sources)
            
            agent = Agent(user_id=user_id, profile_type=profile.value, source=source)
            
            r = random.random()
            if r < 0.85:
                agent.start_session()
            elif r < 0.90:
                agent.start_session()
                agent.state = AgentState.CART
                if self.catalog:
                    prod = random.choice(self.catalog)
                    agent.add_to_cart(prod["product_id"])
            else:
                agent.state = AgentState.COMPLETED
                
            self.agents.append(agent)
            
            ground_truth.append({
                "user_id": user_id,
                "true_profile": profile.value,
                "scenario": self.scenario_config.get("name", "BASELINE")
            })
            
        return ground_truth

    async def run(self, duration_minutes: float):
        logger.info(f"Starting simulation engine with {self.num_agents} agents for {duration_minutes} real minutes.")
        end_time = self.clock.virtual_start + timedelta(seconds=duration_minutes * 60 * self.clock.scale)
        
        self.api_client.start()
        self._running = True
        monitor_task = asyncio.create_task(self._eps_monitor())
        
        tasks = []
        for agent in self.agents:
            tasks.append(
                asyncio.create_task(
                    run_agent(agent, self.clock, end_time, self.scenario_config, self.catalog, self.api_client, self)
                )
            )
            
        await asyncio.gather(*tasks)
        
        self._running = False
        await monitor_task
        
        logger.info("Simulation finished. Stopping API client.")
        await self.api_client.stop()
