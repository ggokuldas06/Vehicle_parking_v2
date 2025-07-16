<template>
  <!--admin dashboard vue component -->
  <div class="admin-dashboard">
    
    <div class="dashboard-header">
      <h1>Admin Dashboard</h1>
      <div class="header-actions">
        <button @click="logout" class="logout-btn">Logout</button>
        <button @click="$emit('view-reports')">View Reports</button>
        
      </div>
    </div>

    <!-- dashboard stats -->
    <div class="stats-grid" v-if="stats">
      <div class="stat-card">
        <div class="stat-icon">📍</div>
        <div class="stat-info">
          <h3>{{ stats.total_locations }}</h3>
          <p>Total Locations</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🏢</div>
        <div class="stat-info">
          <h3>{{ stats.total_lots }}</h3>
          <p>Total Lots</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🅿️</div>
        <div class="stat-info">
          <h3>{{ stats.total_spots }}</h3>
          <p>Total Spots</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🚗</div>
        <div class="stat-info">
          <h3>{{ stats.occupied_spots }}</h3>
          <p>Occupied Spots</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">📊</div>
        <div class="stat-info">
          <h3>{{ stats.occupancy_rate }}%</h3>
          <p>Occupancy Rate</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">👥</div>
        <div class="stat-info">
          <h3>{{ stats.total_users }}</h3>
          <p>Total Users</p>
        </div>
      </div>
    </div>

    <!-- Nav-->
    <div class="nav-tabs">
      <button 
        v-for="tab in tabs" 
        :key="tab.id"
        @click="activeTab = tab.id"
        :class="['tab-btn', { active: activeTab === tab.id }]"
      >
        {{ tab.name }}
      </button>
    </div>

    <!-- Loc Manage-->
    <div v-if="activeTab === 'locations'" class="tab-content">
      <div class="section-header">
        <h2>Locations Management</h2>
        <button @click="showLocationForm = true" class="add-btn">Add Location</button>
      </div>

      <!-- Loc formmodal -->
      <div v-if="showLocationForm" class="modal-overlay" @click="closeLocationForm">
        <div class="modal-content" @click.stop>
          <h3>{{ editingLocation ? 'Edit Location' : 'Add New Location' }}</h3>
          <form @submit.prevent="saveLocation">
            <input v-model="locationForm.name" type="text" placeholder="Location Name (e.g., Chennai)" required />
            <input v-model="locationForm.code" type="number" placeholder="Location Code" required />
            <div class="form-actions">
              <button type="submit" class="save-btn">{{ editingLocation ? 'Update' : 'Create' }}</button>
              <button type="button" @click="closeLocationForm" class="cancel-btn">Cancel</button>
            </div>
          </form>
        </div>
      </div>

      <!-- loc list -->
      <div class="locations-grid">
        <div v-for="location in locations" :key="location.id" class="location-card">
          <div class="location-info">
            <h3>{{ location.name }}</h3>
            <p>Code: {{ location.code }}</p>
            <p>Lots: {{ location.lots_count }}</p>
          </div>
          <div class="location-actions">
            <button @click="viewLots(location)" class="view-btn">View Lots</button>
            <button @click="editLocation(location)" class="edit-btn">Edit</button>
            <button @click="deleteLocation(location.id)" class="delete-btn" :disabled="location.lots_count > 0">Delete</button>
          </div>
        </div>
      </div>
    </div>

    <!-- lots manage -->
    <div v-if="activeTab === 'lots'" class="tab-content">
      <div class="section-header">
        <div>
          <h2>Lots Management</h2>
          <div v-if="selectedLocation" class="breadcrumb">
            <button @click="selectedLocation = null" class="back-btn">← Back to Locations</button>
            <span>{{ selectedLocation.name }}</span>
          </div>
        </div>
        <button v-if="selectedLocation" @click="showLotForm = true" class="add-btn">Add Lot</button>
      </div>

      <!-- loc selection -->
      <div v-if="!selectedLocation" class="location-selection">
        <h3>Select a location to manage lots:</h3>
        <div class="locations-grid">
          <div v-for="location in locations" :key="location.id" @click="selectLocation(location)" class="location-card clickable">
            <h3>{{ location.name }}</h3>
            <p>{{ location.lots_count }} lots</p>
          </div>
        </div>
      </div>

      <!-- Lot Form Modal -->
      <div v-if="showLotForm" class="modal-overlay" @click="closeLotForm">
        <div class="modal-content" @click.stop>
          <h3>{{ editingLot ? 'Edit Lot' : 'Add New Lot' }}</h3>
          <form @submit.prevent="saveLot">
            <input v-model="lotForm.address" type="text" placeholder="Lot Address (e.g., Phoenix Mall)" required />
            <input v-model="lotForm.hour_rate" type="number" placeholder="Rate per Hour (₹)" required />
            <input v-model="lotForm.total_spots" type="number" placeholder="Total Spots" required />
            <div class="form-actions">
              <button type="submit" class="save-btn">{{ editingLot ? 'Update' : 'Create' }}</button>
              <button type="button" @click="closeLotForm" class="cancel-btn">Cancel</button>
            </div>
          </form>
        </div>
      </div>

      <!-- lots list -->
      <div v-if="selectedLocation" class="lots-grid">
        <div v-for="lot in lots" :key="lot.id" class="lot-card">
          <div class="lot-info">
            <h3>{{ lot.address }}</h3>
            <p>Rate: ₹{{ lot.hour_rate }}/hour</p>
            <p>Total Spots: {{ lot.total_spots }}</p>
            <div class="spot-status">
              <span class="available">Available: {{ lot.available_spots }}</span>
              <span class="occupied">Occupied: {{ lot.occupied_spots }}</span>
            </div>
          </div>
          <div class="lot-actions">
            <button @click="viewLotDetails(lot)" class="view-btn">View Details</button>
            <button @click="editLot(lot)" class="edit-btn">Edit</button>
            <button @click="deleteLot(lot.id)" class="delete-btn">Delete</button>
          </div>
        </div>
      </div>
    </div>

    <!-- lot details modal -->
    <div v-if="showLotDetails" class="modal-overlay" @click="showLotDetails = false">
      <div class="modal-content large" @click.stop>
        <h3>Lot Details - {{ selectedLot.address }}</h3>
        <div class="lot-details">
          <div class="details-header">
            <p><strong>Rate:</strong> ₹{{ selectedLot.hour_rate }}/hour</p>
            <p><strong>Total Spots:</strong> {{ selectedLot.total_spots }}</p>
            <p><strong>Available:</strong> {{ selectedLot.available_spots }}</p>
            <p><strong>Occupied:</strong> {{ selectedLot.occupied_spots }}</p>
          </div>
          <div class="spots-grid">
            <div v-for="spot in lotSpots" :key="spot.id" :class="['spot-item', spot.status]">
              <div class="spot-id">{{ spot.id }}</div>
              <div class="spot-status">{{ spot.status }}</div>
              <div v-if="spot.current_reservation" class="reservation-info">
                <p><strong>Vehicle:</strong> {{ spot.current_reservation.vehicle_no }}</p>
                <p><strong>Entry:</strong> {{ formatDateTime(spot.current_reservation.entry_time) }}</p>
                <p><strong>Exit:</strong> {{ formatDateTime(spot.current_reservation.exit_time) }}</p>
                <p><strong>Cost:</strong> ₹{{ spot.current_reservation.cost }}</p>
              </div>
            </div>
          </div>
        </div>
        <button @click="showLotDetails = false" class="close-btn">Close</button>
      </div>
    </div>

    <!-- users management -->
    <div v-if="activeTab === 'users' && !selectedUser" class="tab-content">
      <div class="section-header">
        <h2>Users Management</h2>
        <button @click="exportCSV" class="btn btn-primary" style="width: 180px;">Export All Data (CSV)</button>
      </div>
      <div class="users-table">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Username</th>
              <th>Email</th>
              <th>Role</th>
              <th>Total Reservations</th>
              <th>Active Reservations</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="user in users" :key="user.id">
              <td>{{ user.id }}</td>
              <td>{{ user.username }}</td>
              <td>{{ user.email }}</td>
              <td><span :class="['role-badge', user.role]">{{ user.role }}</span></td>
              <td>{{ user.total_reservations }}</td>
              <td>{{ user.active_reservations }}</td>
              <td>
                <button 
                  @click="viewUserHistory(user)"
                  class="view-history-btn"
                  :disabled="user.total_reservations === 0"
                >
                  View History
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- User History View -->
    <div v-if="activeTab === 'users' && selectedUser" class="tab-content">
      <div class="section-header">
        <button @click="backToUsers" class="back-btn" style="width:200px;">← Back to Users</button>
        <h2>{{ selectedUser.username }}'s Parking History</h2>
        <div class="user-info-summary">
          <span class="user-detail">{{ selectedUser.email }}</span>
          <span :class="['role-badge', selectedUser.role]">{{ selectedUser.role }}</span>
        </div>
      </div>
      
      <div v-if="loadingUserHistory" style="text-align: center; padding: 2rem; color: var(--text-secondary);">
        <p>Loading parking history...</p>
      </div>

      <div v-else-if="userReservationHistory.length === 0" style="text-align: center; padding: 2rem; color: var(--text-secondary);">
        <p>No parking history found for this user.</p>
      </div>

      <div v-else class="locations-grid">
        <div 
          v-for="reservation in userReservationHistory"
          :key="reservation.id"
          :class="['location-card', { 'active': reservation.is_active }]"
        >
          <div class="location-info">
            <h3>{{ reservation.location_name }}</h3>
            <p><strong>Status:</strong> {{ reservation.is_active ? 'Active' : 'Completed' }}</p>
            <p><strong>Address:</strong> {{ reservation.lot_address }}</p>
            <p><strong>Vehicle:</strong> {{ reservation.vehicle_no }}</p>
            <p><strong>Spot:</strong> {{ reservation.spot_id.split('SP')[1] }}</p>
            <p><strong>Entry:</strong> {{ formatDateTime(reservation.entry_time) }}</p>
            <p v-if="!reservation.is_active"><strong>Exit:</strong> {{ formatDateTime(reservation.exit_time) }}</p>
            <p v-if="!reservation.is_active"><strong>Duration:</strong> {{ formatDuration(reservation.duration_minutes) }}</p>
            <p v-if="!reservation.is_active"><strong>Cost:</strong> ₹{{ reservation.cost }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  props: ['username'],
  data() {
    return {
      activeTab: 'locations',
      stats: null,
      locations: [],
      lots: [],
      users: [],
      selectedLocation: null,
      selectedLot: null,
      selectedUser: null,
      userReservationHistory: [],
      loadingUserHistory: false,
      lotSpots: [],
      showLocationForm: false,
      showLotForm: false,
      showLotDetails: false,
      editingLocation: null,
      editingLot: null,
      locationForm: {
        name: '',
        code: ''
      },
      lotForm: {
        address: '',
        hour_rate: '',
        total_spots: ''
      },
      tabs: [
        { id: 'locations', name: 'Locations' },
        { id: 'lots', name: 'Lots' },
        { id: 'users', name: 'Users' }
      ]
    }
  },
  async mounted() {
    await this.loadDashboardStats()
    await this.loadLocations()
    await this.loadUsers()
  },
  methods: {
    async loadDashboardStats() {
      try {
        const response = await fetch('/api/admin/dashboard/stats', {
          credentials: 'include'
        })
        if (response.ok) {
          this.stats = await response.json()
        }
      } catch (error) {
        console.error('Error loading dashboard stats:', error)
      }
    },
    async exportCSV() {
    try {
      const res = await fetch('/api/admin/export-csv', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      alert(data.message);
    } catch (err) {
      console.error('Export error:', err);
      alert('Failed to export data.');
    }
  },

    async loadLocations() {
      try {
        const response = await fetch('/api/admin/locations', {
          credentials: 'include'
        })
        if (response.ok) {
          this.locations = await response.json()
        }
      } catch (error) {
        console.error('Error loading locations:', error)
      }
    },

    async loadLots(locationId) {
      try {
        const response = await fetch(`/api/admin/locations/${locationId}/lots`, {
          credentials: 'include'
        })
        if (response.ok) {
          this.lots = await response.json()
        }
      } catch (error) {
        console.error('Error loading lots:', error)
      }
    },

    async loadUsers() {
      try {
        const response = await fetch('/api/admin/users', {
          credentials: 'include'
        })
        if (response.ok) {
          this.users = await response.json()
        }
      } catch (error) {
        console.error('Error loading users:', error)
      }
    },

    async loadLotSpots(lotId) {
      try {
        const response = await fetch(`/api/admin/lots/${lotId}/spots`, {
          credentials: 'include'
        })
        if (response.ok) {
          this.lotSpots = await response.json()
        }
      } catch (error) {
        console.error('Error loading lot spots:', error)
      }
    },

    async viewUserHistory(user) {
      this.selectedUser = user
      this.loadingUserHistory = true
      
      try {
        const response = await fetch(`/api/admin/users/${user.id}/reservations`, {
          credentials: 'include'
        })
        if (response.ok) {
          this.userReservationHistory = await response.json()
        } else {
          console.error('Failed to load user history')
          this.userReservationHistory = []
        }
      } catch (error) {
        console.error('Error fetching user history:', error)
        this.userReservationHistory = []
      } finally {
        this.loadingUserHistory = false
      }
    },
    
    backToUsers() {
      this.selectedUser = null
      this.userReservationHistory = []
      this.loadingUserHistory = false
    },

    formatDuration(minutes) {
      const hours = Math.floor(minutes / 60)
      const mins = minutes % 60
      return hours > 0 ? `${hours}h ${mins}m` : `${mins}m`
    },

    selectLocation(location) {
      this.selectedLocation = location
      this.loadLots(location.id)
    },

    viewLots(location) {
      this.selectLocation(location)
      this.activeTab = 'lots'
    },

    async viewLotDetails(lot) {
      this.selectedLot = lot
      await this.loadLotSpots(lot.id)
      this.showLotDetails = true
    },

    editLocation(location) {
      this.editingLocation = location
      this.locationForm = {
        name: location.name,
        code: location.code
      }
      this.showLocationForm = true
    },

    editLot(lot) {
      this.editingLot = lot
      this.lotForm = {
        address: lot.address,
        hour_rate: lot.hour_rate,
        total_spots: lot.total_spots
      }
      this.showLotForm = true
    },

    async saveLocation() {
      try {
        const url = this.editingLocation 
          ? `/api/admin/locations/${this.editingLocation.id}`
          : '/api/admin/locations'
        const method = this.editingLocation ? 'PUT' : 'POST'
        
        const response = await fetch(url, {
          method,
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(this.locationForm),
          credentials: 'include'
        })
        
        const data = await response.json()
        if (response.ok) {
          alert(data.message)
          this.closeLocationForm()
          await this.loadLocations()
          await this.loadDashboardStats()
        } else {
          alert(data.error || 'Operation failed')
        }
      } catch (error) {
        alert('Network error')
      }
    },

    async saveLot() {
      try {
        const url = this.editingLot 
          ? `/api/admin/lots/${this.editingLot.id}`
          : `/api/admin/locations/${this.selectedLocation.id}/lots`
        const method = this.editingLot ? 'PUT' : 'POST'
        
        const response = await fetch(url, {
          method,
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(this.lotForm),
          credentials: 'include'
        })
        
        const data = await response.json()
        if (response.ok) {
          alert(data.message)
          this.closeLotForm()
          await this.loadLots(this.selectedLocation.id)
          await this.loadDashboardStats()
        } else {
          alert(data.error || 'Operation failed')
        }
      } catch (error) {
        alert('Network error')
      }
    },

    async deleteLocation(locationId) {
      if (!confirm('Are you sure you want to delete this location?')) return
      
      try {
        const response = await fetch(`/api/admin/locations/${locationId}`, {
          method: 'DELETE',
          credentials: 'include'
        })
        
        const data = await response.json()
        if (response.ok) {
          alert(data.message)
          await this.loadLocations()
          await this.loadDashboardStats()
        } else {
          alert(data.error || 'Delete failed')
        }
      } catch (error) {
        alert('Network error')
      }
    },

    async deleteLot(lotId) {
      if (!confirm('Are you sure you want to delete this lot?')) return
      
      try {
        const response = await fetch(`/api/admin/lots/${lotId}`, {
          method: 'DELETE',
          credentials: 'include'
        })
        
        const data = await response.json()
        if (response.ok) {
          alert(data.message)
          await this.loadLots(this.selectedLocation.id)
          await this.loadDashboardStats()
        } else {
          alert(data.error || 'Delete failed')
        }
      } catch (error) {
        alert('Network error')
      }
    },

    closeLocationForm() {
      this.showLocationForm = false
      this.editingLocation = null
      this.locationForm = { name: '', code: '' }
    },

    closeLotForm() {
      this.showLotForm = false
      this.editingLot = null
      this.lotForm = { address: '', hour_rate: '', total_spots: '' }
    },

    formatDateTime(dateString) {
      return new Date(dateString).toLocaleString()
    },

    async logout() {
      try {
        const response = await fetch('/api/logout', {
          method: 'POST',
          credentials: 'include'
        })
        if (response.ok) {
          this.$emit('logout')
        }
      } catch (error) {
        console.error('Logout error:', error)
      }
    }
  }
}
</script>

<style scoped>

.view-history-btn {
  background-color: #007bff;
  color: white;
  border: none;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.875rem;
  transition: background-color 0.3s;
}

.view-history-btn:hover:not(:disabled) {
  background-color: #0056b3;
}

.view-history-btn:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}

.user-info-summary {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-top: 0.5rem;
}

.user-detail {
  color: #666;
  font-size: 0.875rem;
}

.location-card.active {
  border-color: #28a745;
  background-color: #f8fff9;
}

.location-card.active::before {
  content: "🟢";
  position: absolute;
  top: 10px;
  right: 10px;
  font-size: 12px;
}

.location-card {
  position: relative;
}

/* Your existing styles remain the same */
</style>