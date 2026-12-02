// For the Facebook Instant Game bundle. Await circleSignIn() after FBInstant.initializeAsync() resolves and BEFORE
// CircleCore.init(). CircleCore is unchanged: it keeps sending whatever token is stored.
// If the signed sign-in is not accepted (no secret set yet, or a network error), the old guest name is used.
async function circleSignIn(api) {
  api = api || 'https://12sgi.com/games/api/konane/';
  var token = 'fb:' + FBInstant.player.getID();
  try {
    var info = await FBInstant.player.getSignedPlayerInfoAsync('tribegame-circle');
    var signed = 'fbsig:' + info.getSignature();
    var res = await fetch(api + 'me', { headers: { Authorization: 'Bearer ' + signed } });
    if ((await res.json()).logged_in) token = signed;
  } catch (e) { /* keep the guest name */ }
  sessionStorage.setItem('tribegame.session', token);
}
