<template>
  <div class="reports-container">
    <h2 v-if="isAdmin">Admin Reports Dashboard</h2>
    <h2 v-else>My Parking Reports</h2>

    <div v-if="loading" class="loading">
      Loading reports data...
    </div>

    <div v-else-if="error" class="error">
      {{ error }}
      <button @click="refreshData" class="refresh-btn">Try Again</button>
    </div>

    <div v-else>
      <!-- Admin Reports -->
      <div v-if="isAdmin">
        <!-- Stats Cards -->
        <div class="stats-section">
          <div class="stat-card">
            <h4>Total Locations</h4>
            <p class="stat-value">{{ totalLocations }}</p>
          </div>
          <div class="stat-card">
            <h4>Total Spots</h4>
            <p class="stat-value">{{ totalSpots }}</p>
          </div>
          <div class="stat-card">
            <h4>Occupancy Rate</h4>
            <p class="stat-value">{{ occupancyRate.toFixed(1) }}%</p>
          </div>
          <div class="stat-card">
            <h4>Today's Revenue</h4>
            <p class="stat-value">₹{{ todayRevenue.toFixed(2) }}</p>
          </div>
        </div>

        <!-- Chart.js Charts -->
        <div class="chart-section">
          <h3>Real-time Occupancy Overview</h3>
          <div class="chart-container">
            <canvas id="occupancyChart"></canvas>
          </div>
        </div>

        <div class="chart-section">
          <h3>Revenue Analysis</h3>
          <div class="chart-container">
            <canvas id="revenueChart"></canvas>
          </div>
        </div>

        <!-- Matplotlib Charts -->
        <div class="chart-section">
          <h3>Detailed Visualizations</h3>
          <div class="matplotlib-charts">
            <div class="chart-item">
              <h4>Occupancy Distribution</h4>
              <img 
                :src="occupancyPlotUrl" 
                alt="Occupancy Plot"
                @error="handleImageError"
                v-if="occupancyPlotUrl"
              />
              <p v-else class="no-data">Loading chart...</p>
            </div>
            <div class="chart-item">
              <h4>Revenue Trends</h4>
              <img 
                :src="revenuePlotUrl" 
                alt="Revenue Plot"
                @error="handleImageError"
                v-if="revenuePlotUrl"
              />
              <p v-else class="no-data">Loading chart...</p>
            </div>
          </div>
        </div>
      </div>

      <!-- User Reports -->
      <div v-else>
        <!-- User Stats -->
        <div class="stats-section">
          <div class="stat-card">
            <h4>Total Reservations</h4>
            <p class="stat-value">{{ userStats.totalReservations }}</p>
          </div>
          <div class="stat-card">
            <h4>Total Spent</h4>
            <p class="stat-value">₹{{ userStats.totalSpent }}</p>
          </div>
          <div class="stat-card">
            <h4>Average Cost</h4>
            <p class="stat-value">₹{{ userStats.avgCost }}</p>
          </div>
        </div>

        <!-- User Charts -->
        <div class="chart-section" v-if="userReservations.length > 0">
          <h3>Your Reservation History</h3>
          <div class="chart-container">
            <canvas id="userReservationsChart"></canvas>
          </div>
        </div>

        <div class="chart-section" v-if="userReservations.length > 0">
          <h3>Monthly Spending</h3>
          <div class="chart-container">
            <canvas id="userSpendingChart"></canvas>
          </div>
        </div>

        <div v-if="userReservations.length === 0" class="no-data">
          <p>No reservation history available.</p>
        </div>
      </div>
    </div>

    <button @click="$emit('back')" class="back-button">Back to Dashboard</button>
  </div>
</template>

<script>
import { Chart, registerables } from 'chart.js'
Chart.register(...registerables)

export default {
  name: 'Reports',
  props: ['role', 'user_name', 'id'],
  emits: ['back'],

  data() {
    return {
      loading: true,
      error: null,

      // Chart instances
      occupancyChart: null,
      revenueChart: null,
      userReservationsChart: null,
      userSpendingChart: null,

      // Data
      occupancyData: [],
      revenueData: [],
      userReservations: [],

      // Matplotlib plot URLs
      occupancyPlotUrl: '',
      revenuePlotUrl: '',

      // Stats
      totalLocations: 0,
      totalSpots: 0,
      occupancyRate: 0,
      todayRevenue: 0,
      userStats: {
        totalReservations: 0,
        totalSpent: 0,
        avgCost: 0
      }
    }
  },

  computed: {
    isAdmin() {
      return this.role === 'admin'
    }
  },

  methods: {
    async fetchData() {
      try {
        this.loading = true
        this.error = null

        console.log('Fetching data for role:', this.role, 'User ID:', this.id)

        if (this.isAdmin) {
          await this.fetchAdminData()
        } else {
          await this.fetchUserData()
        }
      } catch (error) {
        console.error('Error fetching data:', error)
        this.error = 'Failed to load report data. Please try again.'
      } finally {
        this.loading = false
      }
    },

    async fetchAdminData() {
      try {
        // Fetch occupancy data
        const occupancyResponse = await fetch('/api/admin/reports/occupancy')
        if (!occupancyResponse.ok) {
          throw new Error(`Occupancy API failed: ${occupancyResponse.status}`)
        }
        this.occupancyData = await occupancyResponse.json()
        console.log('Occupancy data:', this.occupancyData)

        // Fetch revenue data
        const revenueResponse = await fetch('/api/admin/reports/revenue')
        if (!revenueResponse.ok) {
          throw new Error(`Revenue API failed: ${revenueResponse.status}`)
        }
        this.revenueData = await revenueResponse.json()
        console.log('Revenue data:', this.revenueData)

        // Fetch stats
        const statsResponse = await fetch('/api/admin/reports/stats')
        if (!statsResponse.ok) {
          throw new Error(`Stats API failed: ${statsResponse.status}`)
        }
        const stats = await statsResponse.json()
        console.log('Stats data:', stats)

        this.totalLocations = stats.total_locations || 0
        this.totalSpots = stats.total_spots || 0
        this.occupancyRate = stats.occupancy_rate || 0
        this.todayRevenue = stats.today_revenue || 0

        // Set matplotlib plot URLs
        this.occupancyPlotUrl = `/api/admin/reports/occupancy-plot?t=${Date.now()}`
        this.revenuePlotUrl = `/api/admin/reports/revenue-plot?t=${Date.now()}`

        // Wait for DOM to be ready before rendering charts
        await this.$nextTick()
        
        // Use setTimeout to ensure DOM elements are fully available
        setTimeout(() => {
          this.renderOccupancyChart()
          this.renderRevenueChart()
        }, 100)

      } catch (error) {
        console.error('Error in fetchAdminData:', error)
        throw error
      }
    },

    async fetchUserData() {
      try {
        if (!this.id) {
          throw new Error('User ID is required for user reports')
        }

        const response = await fetch(`/api/user/reports/reservations/${this.id}`)
        if (!response.ok) {
          throw new Error(`User API failed: ${response.status}`)
        }

        const data = await response.json()
        console.log('User data:', data)
        
        this.userReservations = data.reservations || []
        this.userStats = data.stats || {
          totalReservations: 0,
          totalSpent: 0,
          avgCost: 0
        }

        await this.$nextTick()
        
        setTimeout(() => {
          this.renderUserCharts()
        }, 100)

      } catch (error) {
        console.error('Error in fetchUserData:', error)
        throw error
      }
    },

    renderOccupancyChart() {
      const ctx = document.getElementById('occupancyChart')
      if (!ctx) {
        console.error('Canvas element occupancyChart not found')
        return
      }

      
      if (!this.occupancyData || this.occupancyData.length === 0) {
        console.warn('No occupancy data available for chart')
        return
      }

      if (this.occupancyChart) {
        this.occupancyChart.destroy()
      }

      try {
        this.occupancyChart = new Chart(ctx, {
          type: 'bar',
          data: {
            labels: this.occupancyData.map(d => d.location_name || 'Unknown'),
            datasets: [
              {
                label: 'Occupied Spots',
                data: this.occupancyData.map(d => d.occupied_spots || 0),
                backgroundColor: 'rgba(255, 99, 132, 0.8)',
                borderColor: 'rgba(255, 99, 132, 1)',
                borderWidth: 1
              },
              {
                label: 'Available Spots',
                data: this.occupancyData.map(d => d.available_spots || 0),
                backgroundColor: 'rgba(75, 192, 192, 0.8)',
                borderColor: 'rgba(75, 192, 192, 1)',
                borderWidth: 1
              }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: {
                position: 'top',
                labels: { usePointStyle: true }
              },
              title: {
                display: true,
                text: 'Current Occupancy by Location',
                font: { size: 16, weight: 'bold' }
              }
            },
            scales: {
              y: {
                beginAtZero: true,
                title: { display: true, text: 'Number of Spots' }
              },
              x: {
                title: { display: true, text: 'Locations' }
              }
            }
          }
        })
        console.log('Occupancy chart rendered successfully')
      } catch (error) {
        console.error('Error rendering occupancy chart:', error)
      }
    },

    renderRevenueChart() {
      const ctx = document.getElementById('revenueChart')
      if (!ctx) {
        console.error('Canvas element revenueChart not found')
        return
      }

      
      if (!this.revenueData || this.revenueData.length === 0) {
        console.warn('No revenue data available for chart')
        return
      }

      if (this.revenueChart) {
        this.revenueChart.destroy()
      }

      try {
        this.revenueChart = new Chart(ctx, {
          type: 'line',
          data: {
            labels: this.revenueData.map(d => {
              
              const date = new Date(d.date)
              return date.toLocaleDateString()
            }),
            datasets: [{
              label: 'Daily Revenue',
              data: this.revenueData.map(d => d.revenue || 0),
              borderColor: 'rgba(54, 162, 235, 1)',
              backgroundColor: 'rgba(54, 162, 235, 0.2)',
              tension: 0.4,
              fill: true,
              pointBackgroundColor: 'rgba(54, 162, 235, 1)',
              pointBorderColor: '#fff',
              pointBorderWidth: 2,
              pointRadius: 4
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { position: 'top' },
              title: {
                display: true,
                text: 'Revenue Trends (Last 30 Days)',
                font: { size: 16, weight: 'bold' }
              }
            },
            scales: {
              y: {
                beginAtZero: true,
                title: { display: true, text: 'Revenue (₹)' },
                ticks: {
                  callback: function(value) {
                    return '₹' + value.toFixed(2)
                  }
                }
              },
              x: {
                title: { display: true, text: 'Date' }
              }
            }
          }
        })
        console.log('Revenue chart rendered successfully')
      } catch (error) {
        console.error('Error rendering revenue chart:', error)
      }
    },

    renderUserCharts() {
      if (this.userReservations.length > 0) {
        this.renderUserReservationsChart()
        this.renderUserSpendingChart()
      }
    },

    renderUserReservationsChart() {
      const ctx = document.getElementById('userReservationsChart')
      if (!ctx) return

      if (this.userReservationsChart) {
        this.userReservationsChart.destroy()
      }

      this.userReservationsChart = new Chart(ctx, {
        type: 'line',
        data: {
          labels: this.userReservations.map(d => d.date.slice(0, 10)),
          datasets: [{
            label: 'Reservation Cost',
            data: this.userReservations.map(d => d.cost),
            borderColor: 'rgba(75, 192, 192, 1)',
            backgroundColor: 'rgba(75, 192, 192, 0.2)',
            tension: 0.4,
            fill: true
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            title: {
              display: true,
              text: 'Your Reservation Costs Over Time',
              font: { size: 16, weight: 'bold' }
            }
          },
          scales: {
            y: {
              beginAtZero: true,
              title: { display: true, text: 'Cost (₹)' }
            }
          }
        }
      })
    },

    renderUserSpendingChart() {
      const ctx = document.getElementById('userSpendingChart')
      if (!ctx) return

      if (this.userSpendingChart) {
        this.userSpendingChart.destroy()
      }

      const monthlySpending = {}
      this.userReservations.forEach(res => {
        const month = res.date.slice(0, 7)
        monthlySpending[month] = (monthlySpending[month] || 0) + res.cost
      })

      this.userSpendingChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: Object.keys(monthlySpending),
          datasets: [{
            data: Object.values(monthlySpending),
            backgroundColor: [
              'rgba(255, 99, 132, 0.8)',
              'rgba(54, 162, 235, 0.8)',
              'rgba(255, 205, 86, 0.8)',
              'rgba(75, 192, 192, 0.8)',
              'rgba(153, 102, 255, 0.8)',
              'rgba(255, 159, 64, 0.8)'
            ]
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            title: {
              display: true,
              text: 'Monthly Spending Distribution',
              font: { size: 16, weight: 'bold' }
            },
            legend: { position: 'bottom' }
          }
        }
      })
    },

    handleImageError(event) {
      console.error('Matplotlib image failed to load:', event.target.src)
      event.target.style.display = 'none'
      const parent = event.target.parentElement
      if (parent) {
        const errorMsg = document.createElement('p')
        errorMsg.textContent = 'Chart could not be loaded. Please check server connection.'
        errorMsg.className = 'chart-error'
        parent.appendChild(errorMsg)
      }
    },

    refreshData() {
      
      this.destroyCharts()
      this.fetchData()
    },

    destroyCharts() {
      if (this.occupancyChart) {
        this.occupancyChart.destroy()
        this.occupancyChart = null
      }
      if (this.revenueChart) {
        this.revenueChart.destroy()
        this.revenueChart = null
      }
      if (this.userReservationsChart) {
        this.userReservationsChart.destroy()
        this.userReservationsChart = null
      }
      if (this.userSpendingChart) {
        this.userSpendingChart.destroy()
        this.userSpendingChart = null
      }
    }
  },

  async mounted() {
    console.log('Reports component mounted with props:', {
      role: this.role,
      user_name: this.user_name,
      id: this.id
    })
    
    
    await this.$nextTick()
    setTimeout(() => {
      this.fetchData()
    }, 50)
  },

  beforeUnmount() {
    this.destroyCharts()
  }
}
</script>

<style scoped>
.reports-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
  background-color: #f8f9fa;
  min-height: 100vh;
}

.loading, .error {
  text-align: center;
  padding: 40px;
  font-size: 18px;
  background: white;
  border-radius: 8px;
  margin: 20px 0;
}

.error {
  color: #dc3545;
  background-color: #f8d7da;
  border: 1px solid #f5c6cb;
}

.refresh-btn {
  background-color: #007bff;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  margin-left: 10px;
}

.refresh-btn:hover {
  background-color: #0056b3;
}

.chart-section {
  margin-bottom: 40px;
  background: white;
  padding: 25px;
  border-radius: 12px;
  box-shadow: 0 4px 6px rgba(0,0,0,0.1);
}

.chart-section h3, .chart-section h4 {
  margin-bottom: 20px;
  color: #333;
  font-weight: 600;
}

.chart-container {
  position: relative;
  height: 400px;
  width: 100%;
}

.matplotlib-charts {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-top: 20px;
}

.chart-item {
  text-align: center;
  background: #f8f9fa;
  padding: 15px;
  border-radius: 8px;
}

.chart-item img {
  max-width: 100%;
  height: auto;
  border: 1px solid #ddd;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.no-data, .chart-error {
  color: #666;
  font-style: italic;
  padding: 40px;
  text-align: center;
  background-color: #f8f9fa;
  border-radius: 8px;
  margin: 20px 0;
}

.chart-error {
  color: #dc3545;
  background-color: #f8d7da;
}

.stats-section {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  margin: 30px 0;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 25px;
  border-radius: 12px;
  text-align: center;
  box-shadow: 0 6px 12px rgba(0,0,0,0.15);
  transition: transform 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.stat-card h4 {
  margin: 0 0 15px 0;
  font-size: 14px;
  opacity: 0.9;
  font-weight: 500;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  margin: 0;
}

.back-button {
  background-color: #007bff;
  color: white;
  border: none;
  padding: 12px 24px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 16px;
  margin-top: 30px;
  transition: all 0.3s;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.back-button:hover {
  background-color: #0056b3;
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0,0,0,0.15);
}

@media (max-width: 768px) {
  .reports-container {
    padding: 15px;
  }
  
  .matplotlib-charts {
    grid-template-columns: 1fr;
  }
  
  .stats-section {
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  }
  
  .chart-container {
    height: 300px;
  }
  
  .chart-section {
    padding: 15px;
  }
}
</style>