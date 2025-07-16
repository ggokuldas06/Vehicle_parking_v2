<template>
  <div class="container">
    <h1>Vehicle Parking</h1>
    <LoginForm
      v-if="currentView === 'login'"
      @toggle="toggleForm"
      @login-success="handleLoginSuccess"
    />
    <RegisterForm
      v-if="currentView === 'register'"
      @toggle="toggleForm"
    />
    <HomePage
      v-if="currentView === 'home' && userRole === 'user'"
      :username="loggedInUsername"
      @logout="handleLogout"
      @view-reports="() => currentView = 'reports'"
    />
    <AdminDashboard
  v-if="currentView === 'home' && userRole === 'admin'"
  :username="loggedInUsername"
  @logout="handleLogout"
  @view-reports="() => currentView = 'reports'"
/>

    <Reports
  v-if="currentView === 'reports'"
  :user_name="loggedInUsername"
  :role="userRole"
  :id="id"
  @back="handleBack"
/>
  </div>
</template>

<script>
import LoginForm from './components/LoginForm.vue'
import RegisterForm from './components/RegisterForm.vue'
import HomePage from './components/HomePage.vue'
import AdminDashboard from './components/AdminDashboard.vue'
import Reports from './components/Reports.vue'

export default {
  components: {
    LoginForm,
    RegisterForm,
    HomePage,
    AdminDashboard,
    Reports
  },
  data() {
    return {
      currentView: 'login',
      loggedInUsername: '',
      userRole: '',
      id: ''
    }
  },
  methods: {
    toggleForm() {
      this.currentView = this.currentView === 'login' ? 'register' : 'login'
    },
    handleBack() {
  this.currentView = 'home'
},
    handleLogout() {
      this.loggedInUsername = ''
      this.userRole = ''
      this.currentView = 'login'
    },
    handleLoginSuccess({ username, role, id }) {
      this.loggedInUsername = username
      this.userRole = role
      this.id=id
      this.currentView = 'home'
    }
  }
}
</script>
