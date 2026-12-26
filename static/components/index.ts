// @ts-nocheck
/**
 * Registre des composants réactifs MelodiJS du module ``melodi_contacts``.
 */
import { MelodiContactSelect } from './melodi-contact-select.js';

export const melodiContactsComponents = {
  'melodi-contact-select': MelodiContactSelect,
  MelodiContactSelect,
};

if (typeof window !== 'undefined') {
  window.melodi = window.melodi || {};
  if (typeof window.melodi.registerComponents === 'function') {
    window.melodi.registerComponents(melodiContactsComponents);
  } else {
    window.melodi.components = Object.assign(window.melodi.components || {}, melodiContactsComponents);
  }
}

export { MelodiContactSelect };
export default melodiContactsComponents;
