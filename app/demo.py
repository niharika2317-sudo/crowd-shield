from app.models import CrowdObservation, DemoScenario


def build_demo_observation(scenario: DemoScenario, default_location: str) -> CrowdObservation:
    if scenario == DemoScenario.overcrowding:
        return CrowdObservation(
            location=default_location,
            source_camera="gate-east-01",
            people_count=220,
            density=0.88,
            avg_speed=1.2,
            speed_spike=0.21,
            direction_variance=0.31,
            stationary_ratio=0.16,
            aggression_score=0.12,
            collapse_count=0,
            restricted_zone_ratio=0.04,
            exit_blockage_score=0.58,
            wrong_way_ratio=0.08,
            snapshot_path="samples/overcrowding.jpg",
            metadata={"scenario": scenario.value},
        )

    if scenario == DemoScenario.stampede:
        return CrowdObservation(
            location=default_location,
            source_camera="platform-north-02",
            people_count=180,
            density=0.91,
            avg_speed=3.4,
            speed_spike=0.67,
            direction_variance=0.71,
            stationary_ratio=0.05,
            aggression_score=0.32,
            collapse_count=1,
            restricted_zone_ratio=0.02,
            exit_blockage_score=0.72,
            wrong_way_ratio=0.18,
            snapshot_path="samples/stampede.jpg",
            metadata={"scenario": scenario.value},
        )

    if scenario == DemoScenario.conflict:
        return CrowdObservation(
            location=default_location,
            source_camera="entry-west-03",
            people_count=64,
            density=0.59,
            avg_speed=2.1,
            speed_spike=0.49,
            direction_variance=0.66,
            stationary_ratio=0.12,
            aggression_score=0.82,
            collapse_count=0,
            restricted_zone_ratio=0.03,
            exit_blockage_score=0.25,
            wrong_way_ratio=0.11,
            snapshot_path="samples/conflict.jpg",
            metadata={"scenario": scenario.value},
        )

    if scenario == DemoScenario.wrong_way:
        return CrowdObservation(
            location=default_location,
            source_camera="subway-lane-04",
            people_count=98,
            density=0.53,
            avg_speed=1.8,
            speed_spike=0.34,
            direction_variance=0.48,
            stationary_ratio=0.09,
            aggression_score=0.08,
            collapse_count=0,
            restricted_zone_ratio=0.07,
            exit_blockage_score=0.19,
            wrong_way_ratio=0.41,
            snapshot_path="samples/wrong-way.jpg",
            metadata={"scenario": scenario.value},
        )

    if scenario == DemoScenario.loitering:
        return CrowdObservation(
            location=default_location,
            source_camera="lobby-south-01",
            people_count=26,
            density=0.28,
            avg_speed=0.18,
            speed_spike=0.04,
            direction_variance=0.12,
            stationary_ratio=0.81,
            aggression_score=0.05,
            collapse_count=0,
            restricted_zone_ratio=0.11,
            exit_blockage_score=0.07,
            wrong_way_ratio=0.02,
            snapshot_path="samples/loitering.jpg",
            metadata={"scenario": scenario.value},
        )

    if scenario == DemoScenario.collapse:
        return CrowdObservation(
            location=default_location,
            source_camera="hall-central-06",
            people_count=52,
            density=0.44,
            avg_speed=1.9,
            speed_spike=0.44,
            direction_variance=0.69,
            stationary_ratio=0.13,
            aggression_score=0.19,
            collapse_count=2,
            restricted_zone_ratio=0.02,
            exit_blockage_score=0.37,
            wrong_way_ratio=0.09,
            snapshot_path="samples/collapse.jpg",
            metadata={"scenario": scenario.value},
        )

    return CrowdObservation(
        location=default_location,
        source_camera="camera-01",
        people_count=38,
        density=0.34,
        avg_speed=0.88,
        speed_spike=0.16,
        direction_variance=0.22,
        stationary_ratio=0.28,
        aggression_score=0.03,
        collapse_count=0,
        restricted_zone_ratio=0.01,
        exit_blockage_score=0.06,
        wrong_way_ratio=0.03,
        snapshot_path="samples/normal.jpg",
        metadata={"scenario": scenario.value},
    )
