/*
 * Copyright (C) 2019. Uber Technologies
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package anotherpackage;

import static com.google.common.truth.Truth.assertThat;

import io.reactivex.rxjava3.core.Observable;
import io.reactivex.rxjava3.core.Observer;
import io.reactivex.rxjava3.disposables.Disposable;
import io.reactivex.rxjava3.exceptions.OnErrorNotImplementedException;
import io.reactivex.rxjava3.observers.DisposableObserver;
import io.reactivex.rxjava3.observers.LambdaConsumerIntrospection;
import io.reactivex.rxjava3.plugins.RxJavaPlugins;
import org.junit.After;
import org.junit.Rule;
import org.junit.Test;
import rxdogtag2.ObserverHandler;
import rxdogtag2.RxDogTag;

public final class RxDogTagConfigurationTest implements DogTagTest {

  @Rule public RxErrorsRule errorsRule = new RxErrorsRule();

  @After
  public void tearDown() {
    RxDogTag.reset();
  }

  @Test
  public void installAndResetObservers() {
    RxDogTag.install();
    assertThat(RxJavaPlugins.getOnFlowableSubscribe()).isNotNull();
    assertThat(RxJavaPlugins.getOnObservableSubscribe()).isNotNull();
    assertThat(RxJavaPlugins.getOnMaybeSubscribe()).isNotNull();
    assertThat(RxJavaPlugins.getOnSingleSubscribe()).isNotNull();
    assertThat(RxJavaPlugins.getOnCompletableSubscribe()).isNotNull();

    RxDogTag.reset();
    assertThat(RxJavaPlugins.getOnFlowableSubscribe()).isNull();
    assertThat(RxJavaPlugins.getOnObservableSubscribe()).isNull();
    assertThat(RxJavaPlugins.getOnMaybeSubscribe()).isNull();
    assertThat(RxJavaPlugins.getOnSingleSubscribe()).isNull();
    assertThat(RxJavaPlugins.getOnCompletableSubscribe()).isNull();
  }

  @Test
  public void customHandlersGoFirst() {
    // A custom customHandler that hides the upstream observer to demonstrate that custom handlers get
    // first pick.
    ObserverHandler customHandler =
        new ObserverHandler() {
          @Override
          public Observer handle(Observable observable, Observer observer) {
            return new LambdaConsumerObserver<Object>() {
              @Override
              public void onSubscribe(Disposable d) {
                observer.onSubscribe(d);
              }

              @Override
              public void onNext(Object o) {
                //noinspection unchecked
                observer.onNext(o);
              }

              @Override
              public void onError(Throwable caughtThrowable) {
                RxJavaPlugins.onError(caughtThrowable);
              }

              @Override
              public void onComplete() {
                observer.onComplete();
              }

              @Override
              public boolean hasCustomOnError() {
                return false;
              }
            };
          }
        };

    RxDogTag.builder().addObserverHandlers(customHandler).install();
    Exception originalException = new RuntimeException("Exception!");
    Observable.error(originalException)
        .subscribe(
            new DisposableObserver<Object>() {
              @Override
              public void onNext(Object o) {}

              @Override
              public void onError(Throwable caughtThrowable) {
                throw new RuntimeException("Another exception");
              }

              @Override
              public void onComplete() {}
            });

    Throwable caughtThrowable = errorsRule.take();
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString()).contains(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
  }

  @Test
  public void customHandlersAreSkippedPastIfNoHandling() {
    // A custom customHandler that doesn't report a LambdaConsumerIntrospection
    ObserverHandler customHandler =
        new ObserverHandler() {
          @Override
          public Observer handle(Observable observable, Observer observer) {
            return observer;
          }
        };

    RxDogTag.builder().addObserverHandlers(customHandler).install();
    Exception originalException = new RuntimeException("Exception!");
    Observable.error(originalException).subscribe();

    Throwable caughtThrowable = errorsRule.take();
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString()).contains(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
  }

  @Test
  public void customPackages() {
    String packageName = getClass().getPackage().getName();

    RxDogTag.builder().addIgnoredPackages(packageName).install();
    Exception originalException = new RuntimeException("Exception!");
    Observable.error(originalException).subscribe();

    Throwable caughtThrowable = errorsRule.take();
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString()).contains(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);

    // Confirm that we ignored the subscribe line in this test because of the matching package.
    assertThat(cause.getStackTrace()[1].toString().startsWith(packageName)).isFalse();
  }

  @Test
  public void disableAnnotations() {
    RxDogTag.builder().disableAnnotations().install();
    Exception originalException = new RuntimeException("Exception!");
    Observable.error(originalException).subscribe();

    Throwable caughtThrowable = errorsRule.take();
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString())
        .doesNotContain(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
  }

  @Test
  public void repackagingOENIEs_onByDefault() {
    RxDogTag.builder().install();
    Exception originalException = new RuntimeException("Exception!");
    OnErrorNotImplementedException wrappedException = new OnErrorNotImplementedException(originalException);
    Observable.error(wrappedException).subscribe();

    Throwable caughtThrowable = errorsRule.take();

    // Confirm it's repackaged
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    assertThat(caughtThrowable).hasMessageThat().isEqualTo(originalException.getMessage());
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString()).contains(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
  }

  @Test
  public void repackagingOENIEs_disabled() {
    RxDogTag.builder().disableRepackagingOnErrorNotImplementedExceptions().install();
    Exception originalException = new RuntimeException("Exception!");
    OnErrorNotImplementedException wrappedException = new OnErrorNotImplementedException(originalException);
    Observable.error(wrappedException).subscribe();

    Throwable caughtThrowable = errorsRule.take();

    // Assert it's the originalException, untouched exception
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable).isSameInstanceAs(wrappedException);
    assertThat(caughtThrowable.getStackTrace()).isEqualTo(wrappedException.getStackTrace());
    assertThat(caughtThrowable).hasMessageThat().isEqualTo(wrappedException.getMessage());
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause).isSameInstanceAs(originalException);
    assertThat(cause.getStackTrace()[1].toString()).contains(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
  }

  @Test
  public void disableGuardObserverChecks_rewritesStacktrace() {
    RxDogTag.builder().guardObserverCallbacks(false).install();

    Exception originalException = new RuntimeException("Exception!");
    Observable.error(originalException).subscribe();

    Throwable caughtThrowable = errorsRule.take();
    assertThat(caughtThrowable).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtThrowable).hasMessageThat().isEqualTo(originalException.getMessage());
    assertThat(caughtThrowable.getStackTrace()).isEmpty();
    Throwable cause = caughtThrowable.getCause();
    assertThat(cause.getStackTrace()[0].getFileName())
        .isEqualTo(getClass().getSimpleName() + ".java");
    assertThat(cause.getStackTrace()[1].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
    assertThat(cause.getStackTrace()[2].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_TRACE_HEADER);
  }

  abstract static class LambdaConsumerObserver<T>
      implements Observer<T>, LambdaConsumerIntrospection {}
}
