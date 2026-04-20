import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


BASE_URL = "https://pokeapi.co/api/v2/"
OUTPUT_FILE = Path("resultados_modulo_9.json")


class PokeAPIError(Exception):
    """Error general al consultar la PokeAPI."""


class PokeAPIClient:
    def __init__(self, base_url: str = BASE_URL, timeout: int = 20) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.cache: Dict[str, Any] = {}

        self.session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def _build_url(self, endpoint_or_url: str) -> str:
        if endpoint_or_url.startswith("http://") or endpoint_or_url.startswith("https://"):
            return endpoint_or_url
        return f"{self.base_url}{endpoint_or_url.lstrip('/')}"

    def get(self, endpoint_or_url: str) -> Dict[str, Any]:
        url = self._build_url(endpoint_or_url)

        if url in self.cache:
            return self.cache[url]

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            raise PokeAPIError(f"Error de red/HTTP al consultar {url}: {exc}") from exc
        except ValueError as exc:
            raise PokeAPIError(f"La respuesta de {url} no es JSON válido.") from exc

        self.cache[url] = data
        return data

    def paginate(self, endpoint_or_url: str) -> List[Dict[str, Any]]:
        url = self._build_url(endpoint_or_url)
        items: List[Dict[str, Any]] = []

        while url:
            data = self.get(url)

            if not isinstance(data, dict) or "results" not in data:
                raise PokeAPIError(f"La respuesta paginada de {url} no tiene el formato esperado.")

            results = data.get("results", [])
            if not isinstance(results, list):
                raise PokeAPIError(f"El campo 'results' de {url} no es una lista.")

            items.extend(results)
            url = data.get("next")

        return items


def normalize_name(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def get_stat_value(pokemon_data: Dict[str, Any], stat_name: str) -> Optional[int]:
    for stat in pokemon_data.get("stats", []):
        if stat.get("stat", {}).get("name") == stat_name:
            return stat.get("base_stat")
    return None


def get_default_pokemon_by_type(client: PokeAPIClient, type_name: str) -> List[Dict[str, Any]]:
    data = client.get(f"type/{normalize_name(type_name)}")
    pokemons: List[Dict[str, Any]] = []

    for item in data.get("pokemon", []):
        pokemon_url = item.get("pokemon", {}).get("url")
        if not pokemon_url:
            continue

        pokemon_data = client.get(pokemon_url)

        # Se usan solamente las formas por defecto para evitar duplicados.
        if pokemon_data.get("is_default"):
            pokemons.append(pokemon_data)

    return pokemons


def get_region_pokedex_name(client: PokeAPIClient, region_name: str) -> str:
    region_name = normalize_name(region_name)

    fallback = {
        "kanto": "kanto",
        "johto": "original-johto",
    }

    try:
        region_data = client.get(f"region/{region_name}")
        pokedexes = [p.get("name") for p in region_data.get("pokedexes", []) if p.get("name")]

        # Preferencias conocidas para esta tarea.
        if region_name == "johto" and "original-johto" in pokedexes:
            return "original-johto"
        if region_name == "kanto" and "kanto" in pokedexes:
            return "kanto"
        if pokedexes:
            return pokedexes[0]
    except PokeAPIError:
        pass

    if region_name in fallback:
        return fallback[region_name]

    raise PokeAPIError(f"No se pudo determinar la Pokédex de la región: {region_name}")


def get_species_in_pokedex(client: PokeAPIClient, pokedex_name: str) -> List[str]:
    pokedex = client.get(f"pokedex/{normalize_name(pokedex_name)}")
    species = []

    for entry in pokedex.get("pokemon_entries", []):
        name = entry.get("pokemon_species", {}).get("name")
        if name:
            species.append(name)

    return species


def extract_evolution_paths(chain_node: Dict[str, Any]) -> List[List[str]]:
    current_name = chain_node.get("species", {}).get("name", "desconocido")
    evolves_to = chain_node.get("evolves_to", [])

    if not evolves_to:
        return [[current_name]]

    paths: List[List[str]] = []
    for child in evolves_to:
        for path in extract_evolution_paths(child):
            paths.append([current_name] + path)

    return paths


def get_species_data(client: PokeAPIClient, species_name: str) -> Dict[str, Any]:
    return client.get(f"pokemon-species/{normalize_name(species_name)}")


def get_evolution_chain_species_set(client: PokeAPIClient, species_name: str) -> List[str]:
    species_data = get_species_data(client, species_name)
    chain_url = species_data.get("evolution_chain", {}).get("url")
    if not chain_url:
        return [normalize_name(species_name)]

    chain_data = client.get(chain_url)
    paths = extract_evolution_paths(chain_data.get("chain", {}))

    names = []
    for path in paths:
        names.extend(path)

    return sorted(set(names))


def answer_fire_in_kanto(client: PokeAPIClient) -> Dict[str, Any]:
    kanto_pokedex = get_region_pokedex_name(client, "kanto")
    kanto_species = set(get_species_in_pokedex(client, kanto_pokedex))

    fire_pokemon = get_default_pokemon_by_type(client, "fire")
    fire_species = {pokemon.get("species", {}).get("name") for pokemon in fire_pokemon}
    fire_species.discard(None)

    result_species = sorted(kanto_species.intersection(fire_species))
    return {
        "pregunta": "¿Cuántos Pokémon de tipo fuego existen en la región de Kanto?",
        "cantidad": len(result_species),
        "pokemon": result_species,
    }


def answer_water_height(client: PokeAPIClient) -> Dict[str, Any]:
    water_pokemon = get_default_pokemon_by_type(client, "water")

    names = sorted(
        pokemon.get("name")
        for pokemon in water_pokemon
        if pokemon.get("height") is not None and pokemon.get("height") > 10
    )

    return {
        "pregunta": "¿Cuáles son los nombres de los Pokémon tipo agua con una altura mayor a 10?",
        "pokemon": names,
        "cantidad": len(names),
    }


def answer_starter_evolution(client: PokeAPIClient, starter_name: str = "bulbasaur") -> Dict[str, Any]:
    species_data = get_species_data(client, starter_name)
    chain_url = species_data.get("evolution_chain", {}).get("url")

    if not chain_url:
        raise PokeAPIError(f"No se encontró cadena evolutiva para {starter_name}.")

    chain_data = client.get(chain_url)
    paths = extract_evolution_paths(chain_data.get("chain", {}))
    formatted_paths = [" -> ".join(path) for path in paths]

    return {
        "pregunta": "Selecciona un Pokémon inicial y describe su cadena evolutiva completa.",
        "pokemon_inicial": starter_name,
        "cadenas": formatted_paths,
    }


def answer_electric_no_evolutions(client: PokeAPIClient) -> Dict[str, Any]:
    electric_pokemon = get_default_pokemon_by_type(client, "electric")
    result = set()

    for pokemon in electric_pokemon:
        species_name = pokemon.get("species", {}).get("name")
        if not species_name:
            continue

        species_data = get_species_data(client, species_name)
        chain_species = get_evolution_chain_species_set(client, species_name)

        # Sin preevolución y sin evoluciones adicionales.
        if species_data.get("evolves_from_species") is None and len(chain_species) == 1:
            result.add(species_name)

    ordered = sorted(result)
    return {
        "pregunta": "¿Qué Pokémon de tipo eléctrico no tienen evoluciones?",
        "pokemon": ordered,
        "cantidad": len(ordered),
    }


def answer_highest_attack_johto(client: PokeAPIClient) -> Dict[str, Any]:
    johto_pokedex = get_region_pokedex_name(client, "johto")
    johto_species = get_species_in_pokedex(client, johto_pokedex)

    best_name = None
    best_attack = -1

    for species_name in johto_species:
        try:
            pokemon_data = client.get(f"pokemon/{species_name}")
        except PokeAPIError:
            continue

        attack = get_stat_value(pokemon_data, "attack")
        if attack is None:
            continue

        if attack > best_attack:
            best_attack = attack
            best_name = pokemon_data.get("name", species_name)

    return {
        "pregunta": "¿Cuál es el Pokémon con el mayor ataque base en la región de Johto?",
        "pokemon": best_name,
        "ataque_base": best_attack,
    }


def answer_fastest_non_legendary(client: PokeAPIClient) -> Dict[str, Any]:
    pokemon_list = client.paginate("pokemon?limit=2000")

    best_name = None
    best_speed = -1

    for item in pokemon_list:
        pokemon_url = item.get("url")
        if not pokemon_url:
            continue

        pokemon_data = client.get(pokemon_url)

        # Evita duplicados por formas alternas.
        if not pokemon_data.get("is_default"):
            continue

        species_url = pokemon_data.get("species", {}).get("url")
        if not species_url:
            continue

        species_data = client.get(species_url)

        # La consigna solo excluye legendarios.
        if species_data.get("is_legendary"):
            continue

        speed = get_stat_value(pokemon_data, "speed")
        if speed is None:
            continue

        if speed > best_speed:
            best_speed = speed
            best_name = pokemon_data.get("name")

    return {
        "pregunta": "¿Cuál es el Pokémon con la velocidad más alta que no sea legendario?",
        "pokemon": best_name,
        "velocidad_base": best_speed,
    }


def answer_common_grass_habitat(client: PokeAPIClient) -> Dict[str, Any]:
    grass_pokemon = get_default_pokemon_by_type(client, "grass")
    counter = Counter()

    for pokemon in grass_pokemon:
        species_name = pokemon.get("species", {}).get("name")
        if not species_name:
            continue

        species_data = get_species_data(client, species_name)
        habitat = species_data.get("habitat")
        habitat_name = habitat.get("name") if habitat else None

        if habitat_name:
            counter[habitat_name] += 1

    if not counter:
        return {
            "pregunta": "¿Cuál es el hábitat más común entre los Pokémon de tipo planta?",
            "habitat": None,
            "cantidad": 0,
        }

    habitat_name, count = counter.most_common(1)[0]
    return {
        "pregunta": "¿Cuál es el hábitat más común entre los Pokémon de tipo planta?",
        "habitat": habitat_name,
        "cantidad": count,
    }


def answer_lowest_weight(client: PokeAPIClient) -> Dict[str, Any]:
    pokemon_list = client.paginate("pokemon?limit=2000")

    lowest_weight = None
    names: List[str] = []

    for item in pokemon_list:
        pokemon_url = item.get("url")
        if not pokemon_url:
            continue

        pokemon_data = client.get(pokemon_url)

        # Se usan las formas por defecto para evitar duplicados innecesarios.
        if not pokemon_data.get("is_default"):
            continue

        weight = pokemon_data.get("weight")
        name = pokemon_data.get("name")

        if weight is None or not name:
            continue

        if lowest_weight is None or weight < lowest_weight:
            lowest_weight = weight
            names = [name]
        elif weight == lowest_weight:
            names.append(name)

    return {
        "pregunta": "¿Qué Pokémon tiene el menor peso registrado en toda la API?",
        "peso_minimo": lowest_weight,
        "pokemon": sorted(names),
    }


def build_answers(client: PokeAPIClient) -> Dict[str, Any]:
    return {
        "clasificacion_por_tipos": {
            "a": answer_fire_in_kanto(client),
            "b": answer_water_height(client),
        },
        "evoluciones": {
            "a": answer_starter_evolution(client, "bulbasaur"),
            "b": answer_electric_no_evolutions(client),
        },
        "estadisticas_de_batalla": {
            "a": answer_highest_attack_johto(client),
            "b": answer_fastest_non_legendary(client),
        },
        "extras": {
            "a": answer_common_grass_habitat(client),
            "b": answer_lowest_weight(client),
        },
    }


def print_answers(answers: Dict[str, Any]) -> None:
    print("\n=== RESULTADOS DEL MÓDULO 9 - POKEAPI ===\n")

    for section_name, section_data in answers.items():
        print(section_name.replace("_", " ").upper())

        for key, value in section_data.items():
            print(f"\n[{key}] {value.get('pregunta', 'Pregunta')}")
            for field, content in value.items():
                if field == "pregunta":
                    continue
                print(f"  - {field}: {content}")

        print("\n" + "-" * 60)


def save_answers(answers: Dict[str, Any], output_file: Path = OUTPUT_FILE) -> None:
    with output_file.open("w", encoding="utf-8") as file:
        json.dump(answers, file, ensure_ascii=False, indent=4)


def main() -> None:
    client = PokeAPIClient()

    try:
        answers = build_answers(client)
        print_answers(answers)
        save_answers(answers)
        print(f"\nResultados guardados en: {OUTPUT_FILE.resolve()}")
    except PokeAPIError as exc:
        print(f"\nERROR: {exc}")
    except KeyboardInterrupt:
        print("\nProceso interrumpido por el usuario.")


if __name__ == "__main__":
    main()
