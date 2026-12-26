// @ts-nocheck
import { createApp } from '/static/base/melodiJS/index.js';
import { store } from './store.js';
import { router } from './router.js';

function loadLabels(): Record<string, string> {
  const el = document.getElementById('melodi-contacts-i18n');
  if (!el) return {};
  try {
    return JSON.parse(el.textContent || '{}');
  } catch (_err) {
    return {};
  }
}

function iconUrl(name: string, fill?: string): string {
  const fn = (window as any)._url;
  if (typeof fn === 'function') return fn('icons', fill ? { name, fill } : { name });
  const q = new URLSearchParams({ name });
  if (fill) q.set('fill', fill);
  return `/static_base_icons?${q.toString()}`;
}

function mountContactsSpa() {
  const host = document.getElementById('melodi-contacts-app');
  if (!host) return;

  const labels = loadLabels();
  let searchTimer: any = null;

  const app = createApp({
    store,
    router,
    data() {
      return {
        labels,
        modalOpen: false,
        editingId: null as string | null,
        form: {
          contact_type: 'person',
          first_name: '',
          last_name: '',
          company_name: '',
          display_name: '',
          email: '',
          phone: '',
          tax_id: '',
          country_code: 'CMR',
          is_customer: true,
          is_supplier: false,
          is_member: false,
          is_partner: false,
          notes: '',
        },
      };
    },
    template: `
      <div>
        <div class="d-flex flex-column flex-md-row justify-content-between align-items-stretch align-items-md-center gap-3 mb-3">
          <div>
            <h1 class="h4 fw-bold mb-1">[[ labels.title ]]</h1>
            <p class="text-muted small mb-0">[[ labels.subtitle ]]</p>
          </div>
          <div class="d-flex flex-column flex-sm-row gap-2">
            <button type="button" class="ds-btn ds-btn-secondary ds-btn-sm" :disabled="$store.state.loading" @click="$store.dispatch('fetchAll')">
              <img :src="icon('refresh')" alt="" width="16" height="16">
              <span>[[ labels.refresh ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-primary ds-btn-sm" @click="openCreate">
              <img :src="icon('add', 'white')" alt="" width="16" height="16">
              <span>[[ labels.newContact ]]</span>
            </button>
          </div>
        </div>

        <div v-if="$store.state.error" class="ds-alert ds-alert-danger mb-3 d-flex justify-content-between align-items-center">
          <span>[[ $store.state.error ]]</span>
          <button type="button" class="ds-close-btn" @click="$store.commit('SET_ERROR', null)">✕</button>
        </div>

        <!-- KPIs -->
        <div class="row g-2 g-md-3 mb-3">
          <div class="col-6 col-md-3">
            <div class="ct-kpi-card">
              <div class="ct-kpi-icon"><img :src="icon('contacts', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="ct-kpi-value">[[ $store.state.stats.total ]]</div>
                <div class="ct-kpi-label">[[ labels.kpiTotal ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ct-kpi-card">
              <div class="ct-kpi-icon"><img :src="icon('person', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="ct-kpi-value">[[ $store.state.stats.persons ]]</div>
                <div class="ct-kpi-label">[[ labels.kpiPersons ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ct-kpi-card">
              <div class="ct-kpi-icon"><img :src="icon('domain', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="ct-kpi-value">[[ $store.state.stats.companies ]]</div>
                <div class="ct-kpi-label">[[ labels.kpiCompanies ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ct-kpi-card">
              <div class="ct-kpi-icon"><img :src="icon('verified', '#10b981')" alt="" width="20" height="20"></div>
              <div>
                <div class="ct-kpi-value">[[ $store.state.stats.customers ]]</div>
                <div class="ct-kpi-label">[[ labels.kpiCustomers ]]</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Filtres -->
        <div class="ds-card p-3 mb-3">
          <div class="ct-tabs-scroll mb-3">
            <button type="button" class="ds-btn ds-btn-sm ct-tab-btn" :class="$store.state.activeTab === 'all' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('all')">[[ labels.tabAll ]]</button>
            <button type="button" class="ds-btn ds-btn-sm ct-tab-btn" :class="$store.state.activeTab === 'persons' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('persons')">[[ labels.tabPersons ]]</button>
            <button type="button" class="ds-btn ds-btn-sm ct-tab-btn" :class="$store.state.activeTab === 'companies' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('companies')">[[ labels.tabCompanies ]]</button>
          </div>
          <div class="row g-2">
            <div class="col-12 col-md-7">
              <input type="search" class="ds-input w-100" :value="$store.state.search" :placeholder="labels.searchPlaceholder" @input="onSearch($event.target.value)" />
            </div>
            <div class="col-12 col-md-5">
              <input type="text" class="ds-input w-100" :value="$store.state.sourceModuleFilter" :placeholder="labels.filterSourcePlaceholder" @input="onSourceFilter($event.target.value)" />
            </div>
          </div>
        </div>

        <div v-if="$store.state.loading" class="ds-card p-3">
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line" style="height: 44px;"></div>
        </div>

        <div v-else-if="$store.state.items.length === 0" class="ds-card p-4 text-center">
          <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
          <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
        </div>

        <div v-else class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <table class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colName ]]</th>
                  <th class="d-none d-sm-table-cell">[[ labels.colContact ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colRoles ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="c in $store.state.items" :key="c.id">
                  <td>
                    <div class="fw-semibold">[[ c.display_name ]]</div>
                    <div class="small text-muted">[[ c.contact_type === 'company' ? labels.typeCompany : labels.typePerson ]]</div>
                  </td>
                  <td class="d-none d-sm-table-cell small">
                    <div v-if="c.email">[[ c.email ]]</div>
                    <div v-if="c.phone" class="text-muted">[[ c.phone ]]</div>
                  </td>
                  <td class="d-none d-md-table-cell">
                    <div class="d-flex flex-wrap gap-1">
                      <span v-if="c.is_customer" class="ds-badge ds-badge-success ds-badge-pill">[[ labels.roleCustomer ]]</span>
                      <span v-if="c.is_supplier" class="ds-badge ds-badge-warning ds-badge-pill">[[ labels.roleSupplier ]]</span>
                      <span v-if="c.is_member" class="ds-badge ds-badge-primary ds-badge-pill">[[ labels.roleMember ]]</span>
                      <span v-if="c.is_partner" class="ds-badge ds-badge-neutral ds-badge-pill">[[ labels.rolePartner ]]</span>
                    </div>
                  </td>
                  <td class="d-none d-md-table-cell">
                    <a v-if="c.source_url" :href="c.source_url" class="ds-badge ds-badge-info ds-badge-pill text-decoration-none">[[ c.source_module ]]</a>
                    <span v-else class="ds-badge ds-badge-info ds-badge-pill">[[ c.source_module ]]</span>
                  </td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEdit(c)"><img :src="icon('edit')" alt="" width="16" height="16"></button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete(c.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="px-3 pb-3">
            <ds-pagination
              :page="$store.state.page"
              :per-page="$store.state.perPage"
              :total="$store.state.total"
              @page-change="onPageChange($event.detail.page)"
              @per-page-change="onPerPageChange($event.detail.perPage)"
            ></ds-pagination>
          </div>
        </div>

        <!-- MODALE -->
        <div v-if="modalOpen" class="ct-modal-backdrop" @click.self="modalOpen = false">
          <div class="ct-modal-dialog">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="h5 fw-bold mb-0">[[ editingId ? labels.edit : labels.newContact ]]</h2>
              <button type="button" class="ds-close-btn" @click="modalOpen = false">✕</button>
            </div>
            <form @submit.prevent="submitForm" class="row g-3">
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldType ]]</label>
                <select class="ds-input w-100" v-model="form.contact_type">
                  <option value="person">[[ labels.typePerson ]]</option>
                  <option value="company">[[ labels.typeCompany ]]</option>
                </select>
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldCountry ]]</label>
                <input type="text" maxlength="3" class="ds-input w-100" v-model="form.country_code" />
              </div>
              <div v-if="form.contact_type === 'person'" class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldFirstName ]]</label>
                <input type="text" class="ds-input w-100" v-model="form.first_name" />
              </div>
              <div v-if="form.contact_type === 'person'" class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldLastName ]]</label>
                <input type="text" class="ds-input w-100" v-model="form.last_name" />
              </div>
              <div v-if="form.contact_type === 'company'" class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldCompanyName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="form.company_name" required />
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldDisplayName ]]</label>
                <input type="text" class="ds-input w-100" v-model="form.display_name" />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldEmail ]]</label>
                <input type="email" class="ds-input w-100" v-model="form.email" />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldPhone ]]</label>
                <input type="text" class="ds-input w-100" v-model="form.phone" />
              </div>
              <div class="col-12 d-flex flex-wrap gap-3">
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="form.is_customer" /> [[ labels.roleCustomer ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="form.is_supplier" /> [[ labels.roleSupplier ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="form.is_member" /> [[ labels.roleMember ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="form.is_partner" /> [[ labels.rolePartner ]]</label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalOpen = false">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    `,
    methods: {
      icon(name: string, fill?: string) {
        return iconUrl(name, fill);
      },
      setTab(tab: string) {
        this.$store.commit('SET_TAB', tab);
        this.$router.push('/' + tab);
        this.$store.dispatch('fetchAll');
      },
      onSearch(val: string) {
        this.$store.commit('SET_SEARCH', val);
        if (searchTimer) clearTimeout(searchTimer);
        searchTimer = setTimeout(() => this.$store.dispatch('fetchAll'), 250);
      },
      onSourceFilter(val: string) {
        this.$store.commit('SET_SOURCE_FILTER', val);
        if (searchTimer) clearTimeout(searchTimer);
        searchTimer = setTimeout(() => this.$store.dispatch('fetchAll'), 250);
      },
      onPageChange(page: number) {
        this.$store.commit('SET_PAGE', page);
        this.$store.dispatch('fetchAll');
      },
      onPerPageChange(perPage: number) {
        this.$store.commit('SET_PER_PAGE', perPage);
        this.$store.dispatch('fetchAll');
      },
      openCreate() {
        this.editingId = null;
        this.form = {
          contact_type: 'person',
          first_name: '',
          last_name: '',
          company_name: '',
          display_name: '',
          email: '',
          phone: '',
          tax_id: '',
          country_code: 'CMR',
          is_customer: true,
          is_supplier: false,
          is_member: false,
          is_partner: false,
          notes: '',
        };
        this.modalOpen = true;
      },
      openEdit(c: any) {
        this.editingId = c.id;
        this.form = {
          contact_type: c.contact_type || 'person',
          first_name: c.first_name || '',
          last_name: c.last_name || '',
          company_name: c.company_name || '',
          display_name: c.display_name || '',
          email: c.email || '',
          phone: c.phone || '',
          tax_id: c.tax_id || '',
          country_code: c.country_code || '',
          is_customer: Boolean(c.is_customer),
          is_supplier: Boolean(c.is_supplier),
          is_member: Boolean(c.is_member),
          is_partner: Boolean(c.is_partner),
          notes: c.notes || '',
        };
        this.modalOpen = true;
      },
      async submitForm() {
        const ok = await this.$store.dispatch('saveContact', {
          id: this.editingId,
          payload: this.form,
          successMessage: this.labels.savedSuccess,
        });
        if (ok) this.modalOpen = false;
      },
      async onDelete(id: string) {
        if (!window.confirm(this.labels.deleteConfirm || 'Confirmer ?')) return;
        await this.$store.dispatch('deleteContact', { id, successMessage: this.labels.deletedSuccess });
      },
    },
    mounted() {
      const hash = (window.location.hash || '').replace(/^#\/?/, '').split('?')[0];
      if (['all', 'persons', 'companies'].includes(hash)) {
        this.$store.commit('SET_TAB', hash);
      }
      this.$store.dispatch('fetchAll');
    },
  });

  app.use(store);
  app.use(router);
  app.mount('#melodi-contacts-app');
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountContactsSpa);
} else {
  mountContactsSpa();
}
