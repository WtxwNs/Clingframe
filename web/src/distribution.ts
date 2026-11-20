declare const __CLINGFRAME_DISTRIBUTION__: {
  assets?: Record<'cloth' | 'paper' | 'design', string>;
  notices?: string;
};

export const distribution = __CLINGFRAME_DISTRIBUTION__;

export function exampleUrl(name: 'cloth' | 'paper' | 'design') {
  return distribution.assets?.[name] || `${import.meta.env.BASE_URL}examples/${name === 'design' ? 'design.png' : `${name}.clingframe`}`;
}
