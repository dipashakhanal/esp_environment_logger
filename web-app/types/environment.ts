export interface EnvironmentReading {
  timestamp: string;

  indoor_temperature:
    | number
    | string
    | null;

  indoor_humidity:
    | number
    | string
    | null;

  outdoor_temperature:
    | number
    | string
    | null;

  outdoor_humidity:
    | number
    | string
    | null;

  outdoor_status?:
    | string
    | null;
}
