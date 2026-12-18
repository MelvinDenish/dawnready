import { Amplify } from 'aws-amplify'
import { fetchAuthSession, getCurrentUser, signIn, signOut, signUp, confirmSignUp, resendSignUpCode } from 'aws-amplify/auth'
import cfg from '../aws-config.json'

Amplify.configure({
  Auth: { Cognito: { userPoolId: cfg.userPoolId, userPoolClientId: cfg.userPoolClientId, loginWith: { email: true } } },
})

export async function idToken(): Promise<string | null> {
  try {
    const s = await fetchAuthSession()
    return s.tokens?.idToken?.toString() ?? null
  } catch {
    return null
  }
}

export async function currentEmail(): Promise<string | null> {
  try {
    const u = await getCurrentUser()
    return u.signInDetails?.loginId ?? u.username
  } catch {
    return null
  }
}

export { signIn, signOut, signUp, confirmSignUp, resendSignUpCode }
