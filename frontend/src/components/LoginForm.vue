<template>
<div style="max-width: 400px; margin: 0 auto; padding: 20px; text-align: center;">
    <h2 style="margin-bottom: 20px; color: #333;">Login</h2>
    <form @submit.prevent="login">
        <div style="display: flex; flex-direction: column; align-items: center; gap: 15px; width: 100%; margin-bottom: 20px;">
            <input v-model="email" type="email" placeholder="Email" required 
                   style="width: 300px; padding: 12px; border: 1px solid #ddd; border-radius: 5px; font-size: 14px;"/>
            <input v-model="password" type="password" placeholder="Password" required 
                   style="width: 300px; padding: 12px; border: 1px solid #ddd; border-radius: 5px; font-size: 14px;"/>
        </div>
        <button type="submit" 
                style="width: 300px; padding: 12px; background-color: #007bff; color: white; border: none; border-radius: 5px; font-size: 16px; cursor: pointer; margin-bottom: 15px;">
            Login
        </button>
    </form>
    <p @click="$emit('toggle')" 
       style="color: #007bff; cursor: pointer; margin: 10px 0; text-decoration: underline;">
       Don't have an account? Register
    </p>
    <p v-if="error" style="color: #dc3545; margin-top: 10px; font-size: 14px;">{{ error }}</p>
</div>
</template>

<script>
export default {
  data() {
    return {
      email: '',
      password: '',
      error: ''
    }
  },
  methods: {
    async login() {
      try {
        const response = await fetch('/api/login', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            email: this.email,
            password: this.password
          })
        });

        const data = await response.json();

        if (data.success) {
          this.$emit('login-success', {
            username: data.username,
            role: data.role,
            id: data.id
          });
        } else {
          this.error = data.message || 'Login failed';
        }
      } catch (err) {
        this.error = 'Server error or network issue';
      }
    }
  }
}
</script>
