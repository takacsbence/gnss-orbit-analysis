# GNSS Orbit Analysis

**GNSS Orbit Analysis** is a Python project for comparing GNSS satellite orbits and clocks derived from broadcast navigation messages, precise products, and State Space Representation (SSR) corrections.

The project supports research and validation workflows aimed at understanding differences between orbit and clock products, evaluating correction performance, and identifying modeling or reference-convention inconsistencies.

## Objectives

- Compute satellite positions and clock offsets from broadcast navigation data.
- Obtain reference satellite positions and clocks from precise GNSS products.
- Compare broadcast and precise solutions at common epochs.
- Decode and analyze SSR orbit and clock corrections.
- Evaluate whether SSR-corrected broadcast solutions agree with precise reference products.
- Investigate the effects of satellite antenna offsets, reference points, and time conventions on comparisons.

## GNSS constellations

The project is designed to work with multiple constellations, including:

- GPS
- Galileo
- GLONASS
- BeiDou

Support for individual data formats, corrections, and processing steps may vary by constellation.

## Data sources and formats

| Data | Purpose |
| --- | --- |
| RINEX navigation | Broadcast ephemerides and satellite clock parameters |
| SP3 | Precise satellite positions and, where available, clock values |
| RTCM SSR | Orbit and clock corrections |
| SPARTN | Orbit and clock corrections, including PointPerfect products |
| ANTEX | Satellite antenna phase-center offsets and related antenna information |

Precise clock products (such as RINEX CLK) may be incorporated into future comparisons. SP3 clock values and dedicated precise clock products should not be treated as interchangeable without checking their conventions and quality.

## Analysis workflow

1. **Load data:** Read navigation, precise orbit, correction, and antenna files.
2. **Select satellites and epochs:** Identify matching observations and valid ephemerides or corrections.
3. **Compute broadcast solutions:** Calculate satellite positions and clock offsets from navigation messages.
4. **Compute precise reference solutions:** Interpolate satellite positions and available clocks from precise products.
5. **Apply SSR corrections:** Correct the broadcast orbit and clock according to the correction message definitions.
6. **Harmonize conventions:** Account for time scales, coordinate frames, satellite reference points, and clock conventions.
7. **Compare and evaluate:** Analyze residuals before and after correction, including radial, along-track, and cross-track components where appropriate.

Conceptually, the analysis compares:

```text
Broadcast orbit and clock ----------------------> Precise reference
           |
           +-- SSR orbit and clock corrections --> Corrected solution
                                                    |
                                                    +--> Residual analysis
```

## Important modeling considerations

Meaningful comparisons require consistent definitions of:

- **Epoch and time scale:** GPS Time, UTC, and constellation-specific time systems must be handled consistently.
- **Reference frame:** Products must be expressed in compatible terrestrial reference frames.
- **Satellite reference point:** Broadcast, precise, and corrected satellite positions may refer to the antenna phase center (APC) or center of mass (COM), depending on the product and its conventions. ANTEX phase-center offsets can be used where a transformation is required.
- **Orbit corrections:** Radial, along-track, and cross-track corrections must be applied with the correct basis vectors and sign conventions.
- **Clock corrections:** Clock datum, signal biases, relativity, and product-specific conventions can affect direct comparisons.
- **Correction validity:** Issue-of-data identifiers, reference epochs, and update intervals must be checked before applying SSR corrections.

These details are essential when interpreting differences between broadcast, SSR-corrected, and precise products.

## Project status

**Under active development.** Current development focuses on broadcast-versus-precise orbit and clock comparisons and the validation of SSR corrections. The analysis methods and interfaces may evolve as additional products and test cases are evaluated.

## Installation and usage

The project is intended for use with Python. Clone the repository:

```bash
git clone https://github.com/takacsbence/gnss-orbit-analysis.git
cd gnss-orbit-analysis
```

Create and activate a virtual environment, then install the dependencies defined by the repository's Python project configuration. The exact setup commands and executable examples should be added once the repository structure and entry points are finalized.

## Related project

[gnss-network-planner](https://github.com/takacsbence/gnss-network-planner) focuses on GNSS monitoring-network planning and satellite visibility analysis. This repository separates orbit-product comparison and SSR-correction validation into a dedicated analysis project.

## Author

Dr. Bence Géza Takács

## License

See the repository's license file, if provided, for licensing terms.
