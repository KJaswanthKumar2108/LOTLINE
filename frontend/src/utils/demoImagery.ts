export interface DemoEvidenceVisual {
  src: string;
  alt: string;
  caption: string;
  label: string;
  category: string;
}

const IMAGERY_MAP: Record<string, DemoEvidenceVisual> = {
  COLD_CHAIN_EXCURSION: {
    src: '/demo-evidence/cold-chain-dock.jpg',
    alt: 'Refrigerated receiving dock and trailer thermal inspection',
    caption: 'Illustrative cold-chain receiving dock & trailer thermal inspection bay.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'Cold-Chain Dock',
  },
  LOGISTICS_DELAY: {
    src: '/demo-evidence/cold-chain-dock.jpg',
    alt: 'Refrigerated transport dock inspection',
    caption: 'Illustrative refrigerated logistics & transit dock operation.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'Refrigerated Transit',
  },
  SUPPLIER_QUALITY: {
    src: '/demo-evidence/dairy-quality-lab.jpg',
    alt: 'Dairy quality-control laboratory sample inspection',
    caption: 'Illustrative QA laboratory dairy sampling and thermal probe verification.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'QA Laboratory',
  },
  MICROBIOLOGICAL_CHECK: {
    src: '/demo-evidence/dairy-quality-lab.jpg',
    alt: 'Microbiological quality-control laboratory bench',
    caption: 'Illustrative microbiological & sensory QA testing bench.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'QA Laboratory',
  },
  PACKAGING_DEFECT: {
    src: '/demo-evidence/cold-chain-dock.jpg',
    alt: 'Vacuum packaging and cold-chain receiving bay',
    caption: 'Illustrative receiving bay and packaging integrity inspection.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'Packaging & Receiving',
  },
  FOREIGN_MATERIAL: {
    src: '/demo-evidence/dairy-quality-lab.jpg',
    alt: 'Food-safety QA inspection bench',
    caption: 'Illustrative quality-control inspection bench.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'QA Inspection',
  },
  MOISTURE_DEVIATION: {
    src: '/demo-evidence/dairy-quality-lab.jpg',
    alt: 'Moisture and quality-control laboratory bench',
    caption: 'Illustrative laboratory moisture & quality verification bench.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'QA Laboratory',
  },
  SENSOR_CALIBRATION: {
    src: '/demo-evidence/cold-chain-dock.jpg',
    alt: 'Cold-storage dock digital temperature telemetry',
    caption: 'Illustrative cold-storage dock & digital temperature telemetry.',
    label: 'Synthetic Demo Evidence — Illustrative',
    category: 'Cold Storage Telemetry',
  },
};

export function getIncidentVisual(incidentType?: string | null): DemoEvidenceVisual {
  const key = (incidentType || '').toUpperCase();
  return (
    IMAGERY_MAP[key] || {
      src: '/demo-evidence/cold-chain-dock.jpg',
      alt: 'Food-safety facility telemetry and inspection',
      caption: 'Illustrative food-safety facility monitoring environment.',
      label: 'Synthetic Demo Evidence — Illustrative',
      category: 'Facility Monitoring',
    }
  );
}
