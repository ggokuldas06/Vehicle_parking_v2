<template>
  <div class="admin-dashboard">
    <!-- Header -->
     <!-- user dashboard vue component -->
    <div class="dashboard-header">
      <div>
        <span class="welcome-text" v-if="currentUser">
          Welcome, {{ username }}
        </span>
      </div>
      <div class="header-actions">
        <button @click="logout" class="logout-btn">
          Logout
        </button>
        <button @click="$emit('view-reports')">View Reports</button>

      </div>
    </div>

    <!-- Navigation Tabs -->
    <div class="nav-tabs">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        @click="activeTab = tab.id"
        :class="['tab-btn', { 'active': activeTab === tab.id }]"
      >
        {{ tab.name }}
      </button>
    </div>

    <!-- Main Content -->
    <div class="tab-content">
      
      <!-- Locations Tab -->
      <div v-if="activeTab === 'locations'">
        <!-- Locations List -->
        <div v-if="!selectedLocation">
          <div class="section-header">
            <h2>Available Parking Locations</h2>
          </div>
          <div class="locations-grid">
            <div 
              v-for="location in locations" 
              :key="location.id"
              @click="selectLocation(location)"
              class="location-card clickable"
            >
              <div class="location-info">
                <h3>{{ location.name }}</h3>
                <p><strong>Code:</strong> {{ location.code }}</p>
                <p>{{ location.lots_count }} parking lots available</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Lots List -->
        <div v-if="selectedLocation && !showLotDetails" style="padding-top: 10px; padding-bottom: 10px;">
          <div class="section-header">
            <h2>Parking Lots in {{ selectedLocation.name }}</h2>
            <button @click="backToLocations" class="back-btn" style="width: 100px;">
              Back to Locations
            </button>
          </div>
          <div class="lots-grid">
            <div 
              v-for="lot in lots" 
              :key="lot.id"
              @click="selectLot(lot)"
              class="lot-card clickable"
            >
              <div class="lot-info">
                <h3>{{ lot.address }}</h3>
                <p><strong>Rate:</strong> ₹{{ lot.hour_rate }}/hour</p>
                <div class="spot-status">
                  <span class="available">Available: {{ lot.available_spots }}</span>
                  <span>Total: {{ lot.total_spots }}</span>
                </div>
                <!-- Reserve Button for Lot -->
                <div class="lot-actions" style="margin-top: 1rem;">
                  <button 
                    @click.stop="showReserveModal(lot)"
                    :disabled="lot.available_spots === 0"
                    :class="['save-btn', { 'disabled': lot.available_spots === 0 }]"
                    style="width: 100%; padding: 0.7rem;"
                  >
                    {{ lot.available_spots === 0 ? 'No Spots Available' : 'Reserve Spot' }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Current Reservations Display -->
        <div v-if="showLotDetails" style="padding-top: 10px; padding-bottom: 100px;">
          <div class="section-header" style="padding-top: 100px; padding-bottom: 100px;">
            <h2>Your Active Reservations - {{ selectedLot.address }}</h2>
            <div class="header-actions">
              <span class="welcome-text">Rate: ₹{{ selectedLot.hour_rate }}/hour</span>
              <button @click="backToLots" class="back-btn">
                Back to Lots
              </button>
            </div>
          </div>
          
          <!-- Active Reservations Grid -->
          <div class="spots-grid">
            <div 
              v-for="reservation in activeReservations" 
              :key="reservation.spot_id"
              class="spot-item occupied"
            >
              <div class="spot-id">{{ reservation.spot_id.split('SP')[1] }}</div>
              <div class="spot-status">Your Reservation</div>
              <div class="reservation-info">
                <p><strong>Vehicle:</strong> {{ reservation.vehicle_no }}</p>
                <p><strong>Since:</strong> {{ formatDateTime(reservation.entry_time) }}</p>
                <button 
                  @click="unreserveSpot(reservation.spot_id)"
                  class="delete-btn"
                  style="width: auto; padding: 0.3rem 0.6rem; font-size: 0.7rem; margin-top: 0.5rem;"
                >
                  End Parking
                </button>
              </div>
            </div>
          </div>
          
          <div v-if="activeReservations.length === 0" style="text-align: center; padding: 2rem; color: var(--text-secondary);">
            <p>No active reservations in this lot.</p>
          </div>
        </div>
      </div>

      <!-- Reservation History Tab -->
      <div v-if="activeTab === 'history'">
        <div class="section-header">
          <h2>My Parking History</h2>
          <button @click="exportUserCSV" class="btn btn-primary" style="width: 200px;">Export My Parking Data</button>
        </div>
        

        <div v-if="reservationHistory.length === 0" style="text-align: center; padding: 2rem; color: var(--text-secondary);">
          <p>No parking history found.</p>
        </div>

        <div v-else class="locations-grid">
          <div 
            v-for="reservation in reservationHistory"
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

    <!-- Reservation Modal -->
    <div v-if="showReservationForm" class="modal-overlay" @click="cancelReservation">
      <div class="modal-content" @click.stop>
        <h3>Reserve Parking Spot</h3>
        <p><strong>Location:</strong> {{ selectedLotForReservation.address }}</p>
        <p><strong>Rate:</strong> ₹{{ selectedLotForReservation.hour_rate }}/hour</p>
        <p><strong>Available Spots:</strong> {{ selectedLotForReservation.available_spots }}</p>
        <p style="font-size: 0.9rem; color: var(--text-secondary); margin-bottom: 1rem;">
          A spot will be automatically assigned to you.
        </p>
        <div>
          <label for="vehicle_no">Vehicle Number:</label>
          <input 
            type="text" 
            id="vehicle_no"
            v-model="reservationForm.vehicle_no"
            placeholder="Enter vehicle number"
          >
        </div>
        <div class="form-actions">
          <button @click="cancelReservation" class="cancel-btn">Cancel</button>
          <button @click="reserveSpot" class="save-btn">Reserve Spot</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  props: ['username'],
  name: 'UserHomepage',
  data() {
    return {
      activeTab: 'locations',
      stats: null,
      locations: [],
      lots: [],
      users: [],
      selectedLocation: null,
      selectedLot: null,
      selectedLotForReservation: null,
      activeReservations: [],
      showLocationForm: false,
      showLotForm: false,
      showLotDetails: false,
      showReservationForm: false,
      showReservationHistory: false,
      editingLocation: null,
      editingLot: null,
      currentUser: null,
      reservationHistory: [],
      locationForm: {
        name: '',
        code: ''
      },
      lotForm: {
        address: '',
        hour_rate: '',
        total_spots: ''
      },
      reservationForm: {
        vehicle_no: ''
      },
      tabs: [
        { id: 'locations', name: 'Locations' },
        { id: 'history', name: 'My Reservations' }
      ]
    }
  },

  methods: {
    async fetchLocations() {
      try {
        const response = await fetch('/api/user/locations');
        if (response.ok) {
          this.locations = await response.json();
        } else {
          console.error('Failed to fetch locations');
        }
      } catch (error) {
        console.error('Error fetching locations:', error);
      }
    },
    async fetchActiveReservationAfterLogin() {
  try {
    const res = await fetch('/api/user/active_reservation');
    const data = await res.json();
    if (data.active && data.reservation) {
      const lotId = data.reservation.lot_id;
      this.selectedLocation = this.locations.find(loc =>
        loc.lots && loc.lots.some(lot => lot.id === lotId)
      ) || this.locations.find(loc => loc.id === lotId); 

      await this.fetchLots(data.reservation.lot_id);  
      this.selectedLot = this.lots.find(lot => lot.id === lotId);

      
      this.fetchActiveReservations(lotId);
    }
  } catch (err) {
    console.error("Error fetching active reservation after login:", err);
  }
},
    async exportUserCSV() {
    try {
      const res = await fetch('/api/user/export-csv', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      alert(data.message);
    } catch (err) {
      console.error('User export error:', err);
      alert('Failed to export parking data.');
    }
  },

    async fetchLots(locationId) {
      try {
        const response = await fetch(`/api/user/locations/${locationId}/lots`);
        if (response.ok) {
          this.lots = await response.json();
          this.selectedLocation = this.locations.find(l => l.id === locationId);
        } else {
          console.error('Failed to fetch lots');
        }
      } catch (error) {
        console.error('Error fetching lots:', error);
      }
    },

    async fetchActiveReservations(lotId) {
      try {
        const response = await fetch(`/api/user/lots/${lotId}/my-reservations`);
        if (response.ok) {
          this.activeReservations = await response.json();
          this.selectedLot = this.lots.find(l => l.id === lotId);
          this.showLotDetails = true;
        } else {
          console.error('Failed to fetch active reservations');
        }
      } catch (error) {
        console.error('Error fetching active reservations:', error);
      }
    },

    async fetchReservationHistory() {
      try {
        const response = await fetch('/api/user/reservations');
        if (response.ok) {
          this.reservationHistory = await response.json();
        } else {
          console.error('Failed to fetch reservation history');
        }
      } catch (error) {
        console.error('Error fetching reservation history:', error);
      }
    },

    selectLocation(location) {
      this.selectedLocation = location;
      this.fetchLots(location.id);
      this.lots = [];
      this.selectedLot = null;
      this.showLotDetails = false;
    },

    selectLot(lot) {
      this.fetchActiveReservations(lot.id);
    },

    showReserveModal(lot) {
      this.selectedLotForReservation = lot;
      this.showReservationForm = true;
    },

    async reserveSpot() {
  if (!this.reservationForm.vehicle_no.trim()) {
    alert('Please enter vehicle number');
    return;
  }

  try {
    const response = await fetch('/api/user/reserve', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        lot_id: this.selectedLotForReservation.id,
        vehicle_no: this.reservationForm.vehicle_no
      })
    });

    const result = await response.json();
    const lotId = this.selectedLotForReservation.id;

    if (response.ok) {
      alert(`Spot reserved successfully!\nAssigned Spot: ${result.reservation.spot_id.split('SP')[1]}\nVehicle: ${result.reservation.vehicle_no}`);
      this.showReservationForm = false;
      this.reservationForm.vehicle_no = '';
      this.selectedLotForReservation = null;

      await this.fetchLots(this.selectedLocation.id);
      await this.fetchActiveReservations(lotId);

    } else {
      alert(result.error || 'Failed to reserve spot');

      
      if (result.error && result.error.toLowerCase().includes('already have an active reservation')) {
        this.showReservationForm = false;
        this.reservationForm.vehicle_no = '';
        this.selectedLotForReservation = null;

        await this.fetchLots(this.selectedLocation.id);
        await this.fetchActiveReservations(lotId);
      }
    }
  } catch (error) {
    console.error('Error reserving spot:', error);  
    alert('Error reserving spot');
  }
},


    async unreserveSpot(spotId) {
      if (!confirm('Are you sure you want to end your parking session?')) {
        return;
      }

      try {
        const response = await fetch('/api/user/unreserve', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            spot_id: spotId
          })
        });

        const result = await response.json();
        
        if (response.ok) {
          alert(`Parking session ended!\nDuration: ${result.duration}\nTotal Cost: ₹${result.cost}`);
          
          this.fetchActiveReservations(this.selectedLot.id);
          
          this.fetchLots(this.selectedLocation.id);
          
          if (this.activeTab === 'history') {
            this.fetchReservationHistory();
          }
        } else {
          alert(result.error || 'Failed to end parking session');
        }
      } catch (error) {
        console.error('Error ending parking session:', error);
        alert('Error ending parking session');
      }
    },

    backToLocations() {
      this.selectedLocation = null;
      this.selectedLot = null;
      this.lots = [];
      this.showLotDetails = false;
    },

    backToLots() {
      this.selectedLot = null;
      this.showLotDetails = false;
    },

    cancelReservation() {
      this.showReservationForm = false;
      this.selectedLotForReservation = null;
      this.reservationForm.vehicle_no = '';
    },

    formatDateTime(dateTime) {
      return new Date(dateTime).toLocaleString();
    },

    formatDuration(minutes) {
      const hours = Math.floor(minutes / 60);
      const mins = minutes % 60;
      return `${hours}h ${mins}m`;
    },

    async logout() {
      try {
        await fetch('/api/logout', { method: 'POST' });
        localStorage.removeItem('user');
        
        window.location.href = '/login';
      } catch (error) {
        console.error('Logout error:', error);
      }
    }
  },

  async mounted() {
    
    this.currentUser = JSON.parse(localStorage.getItem('user') || '{}');
    console.log("Loaded user:", this.currentUser);
    
    
    await this.fetchLocations();
    await this.fetchActiveReservationAfterLogin();
    
  
    if (this.activeTab === 'history') {
      await this.fetchReservationHistory();
    }
  },

  watch: {
    activeTab(newTab) {
      if (newTab === 'history') {
        this.fetchReservationHistory();
      }
    }
  }
}
</script>