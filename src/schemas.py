from pydantic import BaseModel, Field
from typing import Literal, List, Optional


class EnvironmentState(BaseModel):
    water_temperature_celsius: float = Field(description="Water temperature in °C")
    ph_level: float = Field(ge=0, le=14, description="pH level of the water")
    pollution_index: float = Field(ge=0, le=1, description="Pollution level 0.0-1.0")
    biodiversity_index: float = Field(description="Shannon biodiversity index")
    current_biome: str = Field(description="Current biome type")
    light_intensity: Optional[float] = Field(default=None, ge=0, le=1)
    current_speed_ms: Optional[float] = Field(default=None, ge=0)
    dissolved_oxygen_ppm: Optional[float] = Field(default=None, ge=0)


class SpeciesState(BaseModel):
    species_name: str = Field(description="Common name of the species")
    scientific_name: Optional[str] = Field(default=None)
    population_count: int = Field(ge=0, description="Current population count")
    previous_population: Optional[int] = Field(default=None, ge=0)
    average_health: float = Field(ge=0, le=1, description="Average health 0.0-1.0")
    trophic_level: int = Field(ge=1, le=5, description="Trophic level in food web")
    dominant_behavior: str = Field(description="Current dominant behavior state")
    energy_balance: float = Field(description="Net energy gain/loss per tick")
    habitat_zone: Optional[str] = Field(default=None)
    symbiotic_partner: Optional[str] = Field(default=None)

    @property
    def population_change_pct(self) -> Optional[float]:
        if self.previous_population and self.previous_population > 0:
            return ((self.population_count - self.previous_population)
                    / self.previous_population) * 100
        return None

    @property
    def is_declining(self) -> bool:
        change = self.population_change_pct
        return change is not None and change < -5.0

    @property
    def is_stressed(self) -> bool:
        return self.average_health < 0.5 or self.energy_balance < -0.1


class TrophicRelationship(BaseModel):
    predator: str
    prey: str
    interaction_rate: float = Field(ge=0, le=1)


class EcosystemEvent(BaseModel):
    timestamp: float
    event_type: str
    severity: Literal["info", "warning", "critical"]
    species: Optional[str] = None
    details: str
    related_variables: List[str] = Field(default_factory=list)


class EcosystemSnapshot(BaseModel):
    snapshot_id: Optional[str] = None
    timestamp: float
    simulation_tick: Optional[int] = None
    environment: EnvironmentState
    species: List[SpeciesState]
    trophic_relationships: Optional[List[TrophicRelationship]] = None

    @property
    def stressed_species(self) -> List[SpeciesState]:
        return [s for s in self.species if s.is_stressed]

    @property
    def declining_species(self) -> List[SpeciesState]:
        return [s for s in self.species if s.is_declining]

    @property
    def is_bleaching_risk(self) -> bool:
        return self.environment.water_temperature_celsius > 28.0


class EcosystemEvents(BaseModel):
    time_window_seconds: float
    events: List[EcosystemEvent]

    @property
    def critical_events(self) -> List[EcosystemEvent]:
        return [e for e in self.events if e.severity == "critical"]

    @property
    def warning_events(self) -> List[EcosystemEvent]:
        return [e for e in self.events if e.severity == "warning"]


# Response schemas — these constrain Gemini's structured output

class NarrationResponse(BaseModel):
    narration: str = Field(
        description="Educational narration of the current ecosystem state, "
                    "written for students aged 12-18. Max 150 words."
    )
    key_observation: str = Field(
        description="Single most significant observation in one sentence"
    )
    confidence: float = Field(
        ge=0, le=1,
        description="Confidence that the narration accurately reflects the data"
    )
    data_points_used: List[str] = Field(
        description="List of specific data points referenced in the narration",
        default_factory=list
    )


class CausalAnalysis(BaseModel):
    observation: str = Field(description="What the data objectively shows")
    cause: str = Field(description="The most likely root cause identified from the data")
    mechanism: str = Field(description="How the cause leads to the observation")
    prediction: str = Field(description="What may happen next if the trend continues")
    data_support: List[str] = Field(
        description="Specific data points that support this analysis",
        default_factory=list
    )
    confidence: float = Field(ge=0, le=1, description="Confidence in the analysis")


class SpawnCommand(BaseModel):
    action: Literal["spawn", "remove", "modify_environment", "clarify"] = Field(
        description="The type of action to perform"
    )
    target: Optional[str] = Field(default=None, description="Target species or variable")
    parameters: Optional[dict] = Field(default=None, description="Action parameters")
    validation_notes: Optional[str] = Field(default=None, description="Ecological warnings")
    question: Optional[str] = Field(default=None, description="Clarification question if ambiguous")
    ecological_impact: Optional[str] = Field(default=None, description="Predicted ecosystem impact")
